"""Regras do AuthService, chamado sem HTTP contra o banco de teste."""

import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from src.config import envSettings
from src.modules.auth.exceptions import InvalidCredentialsException, TokenInvalidException, UserInactiveException
from src.modules.auth.schemas import AuthenticateSchema
from src.modules.auth.service import AuthService
from tests.helpers import (
    DEFAULT_PASSWORD,
    WRONG_PASSWORD,
    create_role,
    create_user,
    deactivate_user,
    remove_user,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def service(database):
    return AuthService()


def credentials(email, password) -> AuthenticateSchema:
    return AuthenticateSchema(email=email, password=password)


# Autenticação


async def test_issues_a_bearer_token_for_the_user_valid_for_one_day(service):
    user = await create_user()

    issued = await service.authenticate(credentials(user.email, user.password))

    assert (issued.token_type, issued.expires_in) == ("bearer", 86400)
    assert jwt.get_unverified_header(issued.access_token)["alg"] == "HS512"
    claims = jwt.decode(issued.access_token, envSettings.SECRET_KEY, algorithms=["HS512"])
    assert set(claims) == {"sub", "iat", "exp"}
    assert claims["sub"] == user.id
    # `iat` e `exp` vêm de duas leituras do relógio, que podem cair em segundos diferentes.
    assert claims["exp"] - claims["iat"] in (86400, 86401)


async def test_rejects_a_wrong_password(service):
    user = await create_user()

    with pytest.raises(InvalidCredentialsException):
        await service.authenticate(credentials(user.email, WRONG_PASSWORD))


async def test_rejects_an_unknown_email_like_a_wrong_password(service):
    await create_user()

    with pytest.raises(InvalidCredentialsException):
        await service.authenticate(credentials("nobody@example.com", DEFAULT_PASSWORD))


@pytest.mark.parametrize("password", [DEFAULT_PASSWORD, WRONG_PASSWORD], ids=["right", "wrong"])
async def test_rejects_an_inactive_user_before_checking_the_password(service, password):
    user = await create_user(active=False)

    with pytest.raises(UserInactiveException):
        await service.authenticate(credentials(user.email, password))


# Usuário autenticado


def signed(claims: dict, key: str | None = None) -> str:
    return jwt.encode(claims, key or envSettings.SECRET_KEY, algorithm="HS512")


def in_one_hour() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=1)


async def issue_for(service, user) -> str:
    return (await service.authenticate(credentials(user.email, user.password))).access_token


async def assert_token_rejected(service, encoded):
    with pytest.raises(TokenInvalidException):
        await service.get_user_principal(encoded)


async def test_loads_the_authenticated_user_with_only_the_active_roles(service):
    editors = await create_role(name="editors")
    retired = await create_role(name="retired", active=False)
    user = await create_user(full_name="Jane Doe", is_admin=True, roles=[editors, retired])

    principal = await service.get_user_principal(await issue_for(service, user))

    assert principal.model_dump() == {
        "id": uuid.UUID(user.id),
        "full_name": "Jane Doe",
        "email": user.email,
        "is_admin": True,
        "roles": [{"id": editors.id, "name": "editors"}],
    }


async def test_rejects_a_malformed_token(service):
    await assert_token_rejected(service, "not.a.token")


async def test_rejects_a_token_signed_with_another_key(service):
    user = await create_user()

    await assert_token_rejected(service, signed({"sub": user.id, "exp": in_one_hour()}, secrets.token_urlsafe(64)))


async def test_rejects_an_expired_token(service):
    user = await create_user()
    expired_at = datetime.now(timezone.utc) - timedelta(seconds=1)

    await assert_token_rejected(service, signed({"sub": user.id, "exp": expired_at}))


async def test_rejects_a_token_without_sub(service):
    await assert_token_rejected(service, signed({"exp": in_one_hour()}))


async def test_rejects_a_token_without_exp(service):
    user = await create_user()

    await assert_token_rejected(service, signed({"sub": user.id}))


async def test_rejects_a_token_whose_sub_is_not_a_uuid(service):
    await assert_token_rejected(service, signed({"sub": "not-a-uuid", "exp": in_one_hour()}))


@pytest.mark.parametrize("change", [deactivate_user, remove_user], ids=["inactivated", "removed"])
async def test_rejects_a_token_of_a_user_changed_after_it_was_issued(service, change):
    user = await create_user()
    encoded = await issue_for(service, user)

    await change(user.id)

    await assert_token_rejected(service, encoded)

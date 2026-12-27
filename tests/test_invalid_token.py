"""Tokens assinados com a chave da aplicação, mas sem as claims exigidas."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from src.config import envSettings
from tests.helpers import bearer, create_user

pytestmark = pytest.mark.anyio


def signed_token(claims: dict) -> str:
    return jwt.encode(claims, envSettings.SECRET_KEY, algorithm="HS512")


def in_one_hour() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=1)


async def assert_rejected(client, claims):
    response = await client.get("/auth/authenticated", headers=bearer(signed_token(claims)))

    assert response.status_code == 401
    assert response.json() == {"message": "Token is invalid or expired"}


async def test_rejects_a_token_without_sub(client):
    await assert_rejected(client, {"exp": in_one_hour()})


@pytest.mark.parametrize("sub", ["not-a-uuid", "", 123, None], ids=["text", "empty", "number", "null"])
async def test_rejects_a_token_whose_sub_is_not_a_uuid(client, sub):
    await assert_rejected(client, {"sub": sub, "exp": in_one_hour()})


async def test_rejects_a_token_without_exp(client):
    user = await create_user()

    await assert_rejected(client, {"sub": user.id})

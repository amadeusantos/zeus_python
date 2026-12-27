"""O schema oficial: cargas externas (como a massa do k6) escrevem direto nas tabelas."""

import pytest

from src.infrastructure.persistence.tortoise_orm.models import User
from tests.helpers import bearer, create_role, create_user_with_token

pytestmark = pytest.mark.anyio


async def test_role_linked_through_official_role_id_column_is_returned(client):
    user, token = await create_user_with_token(client)
    role = await create_role(name="EDITOR")

    await User._meta.db.execute_query(
        "INSERT INTO user_roles (users_id, role_id) VALUES ($1, $2)", [user.id, str(role.id)]
    )
    response = await client.get("/auth/authenticated", headers=bearer(token))

    assert response.status_code == 200
    assert [linked["name"] for linked in response.json()["roles"]] == ["EDITOR"]

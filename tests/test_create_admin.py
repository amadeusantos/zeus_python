"""Admin inicial: a regra, chamada contra o banco de teste, e o comando que a executa."""

import asyncio

import pytest

from src.create_admin import AdminEmailInUseError, create_admin
from src.modules.user.models import User
from tests.helpers import DEFAULT_PASSWORD, WRONG_PASSWORD, bearer, create_user, login

pytestmark = pytest.mark.anyio

ADMIN_EMAIL = "admin@example.com"


async def stored_users() -> list[tuple]:
    return await User.all().order_by("email").values_list(
        "full_name", "email", "password", "active", "is_admin"
    )


async def test_creates_an_active_admin_who_can_log_in_and_use_admin_routes(client):
    assert await create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD) is True

    token = await login(client, ADMIN_EMAIL, DEFAULT_PASSWORD)
    response = await client.get("/users", headers=bearer(token))

    assert response.status_code == 200, response.text
    assert [(u["full_name"], u["email"], u["active"], u["is_admin"]) for u in response.json()["result"]] == [
        ("Admin", ADMIN_EMAIL, True, True)
    ]


async def test_running_again_neither_duplicates_the_admin_nor_changes_the_password(database):
    await create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD)
    created = await stored_users()

    assert await create_admin(ADMIN_EMAIL, WRONG_PASSWORD) is False

    assert await stored_users() == created


@pytest.mark.parametrize(
    "existing",
    [{"is_admin": False}, {"is_admin": True, "active": False}, {"is_admin": False, "active": False}],
    ids=["common", "inactive-admin", "inactive-common"],
)
async def test_refuses_an_email_of_a_user_who_is_not_an_active_admin(database, existing):
    await create_user(email=ADMIN_EMAIL, **existing)
    before = await stored_users()

    with pytest.raises(AdminEmailInUseError):
        await create_admin(ADMIN_EMAIL, WRONG_PASSWORD)

    assert await stored_users() == before


async def test_simultaneous_runs_leave_a_single_admin(database):
    results = await asyncio.gather(
        create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD), create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD)
    )

    assert sorted(results) == [False, True]
    assert len(await stored_users()) == 1

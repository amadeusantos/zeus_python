import re
import uuid

import pytest

from tests.helpers import DEFAULT_PASSWORD, bearer, create_admin_with_token, create_role, create_user, login

pytestmark = pytest.mark.anyio

USER_NOT_FOUND = {"message": "User not found"}
EMAIL_ALREADY_EXISTS = {"message": "User email already exists"}


@pytest.fixture
async def admin_client(client):
    _, token = await create_admin_with_token(client)
    client.headers.update(bearer(token))
    return client


def new_user(**overrides):
    return {"full_name": "Jane Doe", "email": "jane@example.com", "password": DEFAULT_PASSWORD, **overrides}


def role_ids(*roles):
    return [str(role.id) for role in roles]


def summaries(*roles):
    return sorted(({"id": str(role.id), "name": role.name} for role in roles), key=lambda role: role["name"])


def with_sorted_roles(body):
    # A API não define a ordem das roles de um usuário.
    return {**body, "roles": sorted(body["roles"], key=lambda role: role["name"])}


async def get_user(client, user_id):
    response = await client.get(f"/users/{user_id}")
    assert response.status_code == 200, f"get failed: {response.status_code} {response.text}"
    return with_sorted_roles(response.json())


async def test_creates_a_user_with_roles(admin_client):
    editors = await create_role(name="editors")
    retired = await create_role(name="retired", active=False)

    response = await admin_client.post("/users", json=new_user(role_ids=role_ids(editors, retired)))

    assert response.status_code == 201
    body = response.json()
    assert with_sorted_roles(body) == {
        "id": body["id"],
        "full_name": "Jane Doe",
        "email": "jane@example.com",
        "active": True,
        "is_admin": False,
        # Ao contrário de /auth/authenticated, inclui as roles inativas.
        "roles": summaries(editors, retired),
    }
    assert await get_user(admin_client, body["id"]) == with_sorted_roles(body)
    assert await login(admin_client, "jane@example.com", DEFAULT_PASSWORD)


async def test_creates_an_inactive_admin_without_roles(admin_client):
    response = await admin_client.post("/users", json=new_user(active=False, is_admin=True))

    assert response.status_code == 201
    body = response.json()
    assert (body["active"], body["is_admin"], body["roles"]) == (False, True, [])


async def test_returns_409_when_creating_with_an_existing_email(admin_client):
    existing = await create_user(email="jane@example.com")

    response = await admin_client.post("/users", json=new_user(email=existing.email))

    assert response.status_code == 409
    assert response.json() == EMAIL_ALREADY_EXISTS


# Cada senha é derivada de uma válida e viola uma única regra.
@pytest.mark.parametrize(
    "password, error_type, message",
    [
        (DEFAULT_PASSWORD[:7], "string_too_short", "String should have at least 8 characters"),
        (DEFAULT_PASSWORD.lower(), "value_error", "Value error, missing uppercase letter"),
        (DEFAULT_PASSWORD.upper(), "value_error", "Value error, missing lowercase letter"),
        (re.sub(r"\d", "", DEFAULT_PASSWORD), "value_error", "Value error, missing digit"),
        (re.sub(r"[^0-9a-zA-Z]", "", DEFAULT_PASSWORD), "value_error", "Value error, missing special character"),
    ],
    ids=["too-short", "no-uppercase", "no-lowercase", "no-digit", "no-special-character"],
)
async def test_returns_422_for_each_password_rule(admin_client, password, error_type, message):
    response = await admin_client.post("/users", json=new_user(password=password))

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["loc"] == ["body", "password"]
    assert error["type"] == error_type
    assert error["msg"] == message


async def test_returns_a_user_with_roles(admin_client):
    editors = await create_role(name="editors")
    retired = await create_role(name="retired", active=False)
    user = await create_user(full_name="Jane Doe", active=False, roles=[editors, retired])

    body = await get_user(admin_client, user.id)

    assert body == {
        "id": user.id,
        "full_name": "Jane Doe",
        "email": user.email,
        "active": False,
        "is_admin": False,
        "roles": summaries(editors, retired),
    }


async def test_patch_changes_only_the_sent_fields(admin_client):
    editors = await create_role(name="editors")
    user = await create_user(full_name="Jane Doe", roles=[editors])
    before = await get_user(admin_client, user.id)

    response = await admin_client.patch(f"/users/{user.id}", json={"full_name": "Jane Roe"})

    assert response.status_code == 200
    expected = {**before, "full_name": "Jane Roe"}
    assert response.json() == expected
    assert await get_user(admin_client, user.id) == expected


async def test_patch_changes_email_and_flags(admin_client):
    user = await create_user()

    response = await admin_client.patch(
        f"/users/{user.id}", json={"email": "new@example.com", "active": False, "is_admin": True}
    )

    assert response.status_code == 200
    body = response.json()
    assert (body["email"], body["active"], body["is_admin"]) == ("new@example.com", False, True)
    assert await get_user(admin_client, user.id) == body


async def test_patch_accepts_the_current_email_of_the_user(admin_client):
    user = await create_user()

    response = await admin_client.patch(f"/users/{user.id}", json={"email": user.email})

    assert response.status_code == 200
    assert response.json()["email"] == user.email


async def test_patch_returns_409_for_the_email_of_another_user_and_changes_nothing(admin_client):
    other = await create_user()
    editors = await create_role(name="editors")
    user = await create_user(roles=[editors])
    before = await get_user(admin_client, user.id)

    response = await admin_client.patch(
        f"/users/{user.id}", json={"email": other.email, "full_name": "Jane Roe", "role_ids": []}
    )

    assert response.status_code == 409
    assert response.json() == EMAIL_ALREADY_EXISTS
    assert await get_user(admin_client, user.id) == before


async def test_patch_replaces_the_roles(admin_client):
    removed = await create_role(name="removed")
    kept = await create_role(name="kept")
    added = await create_role(name="added")
    user = await create_user(roles=[removed, kept])

    response = await admin_client.patch(f"/users/{user.id}", json={"role_ids": role_ids(kept, added)})

    assert response.status_code == 200
    assert with_sorted_roles(response.json())["roles"] == summaries(kept, added)
    assert (await get_user(admin_client, user.id))["roles"] == summaries(kept, added)


async def test_patch_with_an_empty_role_list_removes_all_roles(admin_client):
    user = await create_user(roles=[await create_role(), await create_role()])

    response = await admin_client.patch(f"/users/{user.id}", json={"role_ids": []})

    assert response.status_code == 200
    assert response.json()["roles"] == []
    assert (await get_user(admin_client, user.id))["roles"] == []


async def test_deletes_a_user(admin_client):
    user = await create_user(roles=[await create_role()])

    response = await admin_client.delete(f"/users/{user.id}")

    assert response.status_code == 204
    assert response.content == b""
    after = await admin_client.get(f"/users/{user.id}")
    assert after.status_code == 404
    assert after.json() == USER_NOT_FOUND


@pytest.mark.parametrize(
    "method, payload",
    [("GET", None), ("PATCH", {"full_name": "Jane Roe"}), ("DELETE", None)],
)
async def test_returns_404_for_an_unknown_user(admin_client, method, payload):
    response = await admin_client.request(method, f"/users/{uuid.uuid4()}", json=payload)

    assert response.status_code == 404
    assert response.json() == USER_NOT_FOUND

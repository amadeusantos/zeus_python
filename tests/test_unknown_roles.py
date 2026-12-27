"""`role_ids` com role inexistente: 404 e nada muda."""

import uuid

import pytest

from tests.helpers import DEFAULT_PASSWORD, bearer, create_admin_with_token, create_role, create_user

pytestmark = pytest.mark.anyio

ROLE_NOT_FOUND = {"message": "Role not found"}
EMAIL_ALREADY_EXISTS = {"message": "User email already exists"}


@pytest.fixture
async def admin_client(client):
    _, token = await create_admin_with_token(client)
    client.headers.update(bearer(token))
    return client


def new_user(**overrides):
    return {"full_name": "Jane Doe", "email": "jane@example.com", "password": DEFAULT_PASSWORD, **overrides}


async def get_json(client, path, **params):
    response = await client.get(path, params=params)
    assert response.status_code == 200, f"get failed: {response.status_code} {response.text}"
    return response.json()


@pytest.mark.parametrize("with_existing_role", [False, True], ids=["only-unknown", "mixed"])
async def test_creation_with_an_unknown_role_creates_no_user(admin_client, with_existing_role):
    role_ids = [str(uuid.uuid4())]
    if with_existing_role:
        role_ids.append(str((await create_role()).id))

    response = await admin_client.post("/users", json=new_user(role_ids=role_ids))

    assert response.status_code == 404
    assert response.json() == ROLE_NOT_FOUND
    assert (await get_json(admin_client, "/users", email="jane@example.com"))["total_items"] == 0


@pytest.mark.parametrize("with_existing_role", [False, True], ids=["only-unknown", "mixed"])
async def test_patch_with_an_unknown_role_changes_neither_fields_nor_roles(admin_client, with_existing_role):
    user = await create_user(roles=[await create_role()])
    before = await get_json(admin_client, f"/users/{user.id}")
    role_ids = [str(uuid.uuid4())]
    if with_existing_role:
        role_ids.append(str((await create_role()).id))

    response = await admin_client.patch(
        f"/users/{user.id}",
        json={"full_name": "Jane Roe", "email": "new@example.com", "active": False, "role_ids": role_ids},
    )

    assert response.status_code == 404
    assert response.json() == ROLE_NOT_FOUND
    assert await get_json(admin_client, f"/users/{user.id}") == before


async def test_accepts_repeated_and_inactive_role_ids(admin_client):
    active = await create_role(name="editors")
    inactive = await create_role(name="retired", active=False)
    repeated = [str(active.id), str(active.id).upper(), str(inactive.id), str(inactive.id)]
    expected = sorted([str(active.id), str(inactive.id)])

    created = await admin_client.post("/users", json=new_user(role_ids=repeated))
    assert created.status_code == 201, created.text
    assert sorted(role["id"] for role in created.json()["roles"]) == expected

    user = await create_user()
    patched = await admin_client.patch(f"/users/{user.id}", json={"role_ids": repeated})
    assert patched.status_code == 200, patched.text
    assert sorted(role["id"] for role in patched.json()["roles"]) == expected


async def test_creation_reports_the_repeated_email_before_the_unknown_role(admin_client):
    existing = await create_user()

    response = await admin_client.post("/users", json=new_user(email=existing.email, role_ids=[str(uuid.uuid4())]))

    assert response.status_code == 409
    assert response.json() == EMAIL_ALREADY_EXISTS


async def test_patch_reports_the_repeated_email_before_the_unknown_role(admin_client):
    other = await create_user()
    user = await create_user(roles=[await create_role()])
    before = await get_json(admin_client, f"/users/{user.id}")

    response = await admin_client.patch(
        f"/users/{user.id}", json={"email": other.email, "role_ids": [str(uuid.uuid4())]}
    )

    assert response.status_code == 409
    assert response.json() == EMAIL_ALREADY_EXISTS
    assert await get_json(admin_client, f"/users/{user.id}") == before

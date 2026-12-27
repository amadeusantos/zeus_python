"""`null` explícito em campos que não o aceitam: 422 e nada muda."""

import pytest

from tests.helpers import DEFAULT_PASSWORD, bearer, create_admin_with_token, create_role, create_user

pytestmark = pytest.mark.anyio

USER_PATCH_FIELDS = ["full_name", "email", "active", "is_admin"]
ROLE_PATCH_FIELDS = ["name", "description", "active"]
USER_CREATE_FIELDS = ["active", "is_admin"]
ROLE_CREATE_FIELDS = ["active"]


@pytest.fixture
async def admin_client(client):
    _, token = await create_admin_with_token(client)
    client.headers.update(bearer(token))
    return client


def assert_null_rejected(response, field):
    assert response.status_code == 422, response.text
    body = response.json()
    assert set(body) == {"detail"}
    assert [error["loc"] for error in body["detail"]] == [["body", field]]


async def get_json(client, path, **params):
    response = await client.get(path, params=params)
    assert response.status_code == 200, f"get failed: {response.status_code} {response.text}"
    return response.json()


def new_user(**overrides):
    return {"full_name": "Jane Doe", "email": "jane@example.com", "password": DEFAULT_PASSWORD, **overrides}


def new_role(**overrides):
    return {"name": "editors", "description": "Edits things", **overrides}


@pytest.mark.parametrize("field", USER_PATCH_FIELDS)
async def test_user_patch_rejects_null_and_changes_nothing(admin_client, field):
    user = await create_user(roles=[await create_role()])
    before = await get_json(admin_client, f"/users/{user.id}")

    response = await admin_client.patch(f"/users/{user.id}", json={field: None, "role_ids": []})

    assert_null_rejected(response, field)
    assert await get_json(admin_client, f"/users/{user.id}") == before


@pytest.mark.parametrize("field", ROLE_PATCH_FIELDS)
async def test_role_patch_rejects_null_and_changes_nothing(admin_client, field):
    role = await create_role(name="editors")
    before = await get_json(admin_client, f"/roles/{role.id}")

    response = await admin_client.patch(f"/roles/{role.id}", json={"name": "writers", field: None})

    assert_null_rejected(response, field)
    assert await get_json(admin_client, f"/roles/{role.id}") == before


@pytest.mark.parametrize("field", USER_CREATE_FIELDS)
async def test_user_creation_rejects_null_and_creates_nothing(admin_client, field):
    response = await admin_client.post("/users", json=new_user(**{field: None}))

    assert_null_rejected(response, field)
    assert (await get_json(admin_client, "/users", email="jane@example.com"))["total_items"] == 0


@pytest.mark.parametrize("field", ROLE_CREATE_FIELDS)
async def test_role_creation_rejects_null_and_creates_nothing(admin_client, field):
    response = await admin_client.post("/roles", json=new_role(**{field: None}))

    assert_null_rejected(response, field)
    assert (await get_json(admin_client, "/roles", name="editors"))["total_items"] == 0


async def test_user_patch_still_accepts_omitted_fields_and_null_role_ids(admin_client):
    user = await create_user(roles=[await create_role()])
    before = await get_json(admin_client, f"/users/{user.id}")

    response = await admin_client.patch(f"/users/{user.id}", json={"role_ids": None})

    assert response.status_code == 200
    assert response.json() == before


async def test_role_patch_still_accepts_an_empty_payload(admin_client):
    role = await create_role()
    before = await get_json(admin_client, f"/roles/{role.id}")

    response = await admin_client.patch(f"/roles/{role.id}", json={})

    assert response.status_code == 200
    assert response.json() == before


async def test_creation_still_applies_the_defaults_to_omitted_fields(admin_client):
    user = await admin_client.post("/users", json=new_user())
    role = await admin_client.post("/roles", json=new_role())

    assert (user.status_code, role.status_code) == (201, 201)
    assert (user.json()["active"], user.json()["is_admin"], role.json()["active"]) == (True, False, True)


@pytest.mark.parametrize(
    ("schema", "fields"),
    [
        ("UserUpdateSchema", USER_PATCH_FIELDS),
        ("RoleUpdateSchema", ROLE_PATCH_FIELDS),
        ("UserCreateSchema", USER_CREATE_FIELDS),
        ("RoleCreateSchema", ROLE_CREATE_FIELDS),
    ],
)
async def test_openapi_documents_the_fields_as_not_nullable(client, schema, fields):
    document = (await client.get("/openapi.json")).json()
    properties = document["components"]["schemas"][schema]["properties"]

    for field in fields:
        # Um campo que aceita null sai como `anyOf`; um default null também o sugeriria.
        assert "type" in properties[field], field
        assert properties[field].get("default", "omitted") is not None, field

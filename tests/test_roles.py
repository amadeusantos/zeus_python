import uuid

import pytest

from src.infrastructure.persistence.tortoise_orm.models import Role, User
from tests.helpers import (
    bearer,
    create_admin_with_token,
    create_role,
    create_user,
    create_user_with_token,
)

pytestmark = pytest.mark.anyio

ROLE_NOT_FOUND = {"message": "Role not found"}
NAME_ALREADY_EXISTS = {"message": "Role name already exists"}

# As cinco rotas, com um payload válido onde há corpo: o que barra a requisição é só o acesso.
ROUTES = [
    pytest.param("GET", "/roles", None, id="list"),
    pytest.param("POST", "/roles", {"name": "intruders", "description": "x"}, id="create"),
    pytest.param("GET", "/roles/{id}", None, id="get"),
    pytest.param("PATCH", "/roles/{id}", {"name": "intruders"}, id="update"),
    pytest.param("DELETE", "/roles/{id}", None, id="delete"),
]


@pytest.fixture
async def admin(client):
    _, token = await create_admin_with_token(client)
    return bearer(token)


def items_of(response) -> list[dict]:
    assert response.status_code == 200, response.text
    body = response.json()
    # Defeito do ticket 03a: os itens vêm em `results`; o contrato esperado é `result`.
    assert set(body) == {"page", "size", "total_items", "total_pages", "results"}
    return body["results"]


def names_of(response) -> list[str]:
    return [role["name"] for role in items_of(response)]


def pagination_of(response) -> tuple[int, int, int, int]:
    body = response.json()
    return body["page"], body["size"], body["total_items"], body["total_pages"]


async def create_roles(*names: str) -> None:
    for name in names:
        await create_role(name=name)


def as_json(role: Role) -> dict:
    return {"id": str(role.id), "name": role.name, "description": role.description, "active": role.active}


async def stored_roles() -> list[tuple[str, str, bool]]:
    return await Role.all().order_by("name").values_list("name", "description", "active")


async def count_associations() -> int:
    # SQL sem nomes de coluna: enxerga linhas órfãs e não depende do nome da coluna do pivot.
    rows = await User._meta.db.execute_query_dict("SELECT COUNT(*) AS total FROM user_roles")
    return rows[0]["total"]


# Listagem


async def test_lists_the_first_page_of_ten_roles_by_default(client, admin):
    role = await create_role(name="editors")

    response = await client.get("/roles", headers=admin)

    assert items_of(response) == [as_json(role)]
    assert pagination_of(response) == (1, 10, 1, 1)


async def test_lists_no_roles_when_there_are_none(client, admin):
    response = await client.get("/roles", headers=admin)

    assert items_of(response) == []
    assert pagination_of(response) == (1, 10, 0, 0)


@pytest.mark.parametrize(
    ("page", "names"),
    [(1, ["alpha", "bravo"]), (2, ["charlie", "delta"]), (3, ["echo"]), (4, [])],
)
async def test_paginates_the_roles(client, admin, page, names):
    await create_roles("delta", "alpha", "echo", "charlie", "bravo")

    response = await client.get("/roles", params={"page": page, "size": 2, "ordering": "name"}, headers=admin)

    assert names_of(response) == names
    assert pagination_of(response) == (page, 2, 5, 3)


@pytest.mark.parametrize(
    ("ordering", "names"),
    [("name", ["alpha", "bravo", "charlie"]), ("-name", ["charlie", "bravo", "alpha"])],
)
async def test_orders_the_roles(client, admin, ordering, names):
    await create_roles("bravo", "charlie", "alpha")

    response = await client.get("/roles", params={"ordering": ordering}, headers=admin)

    assert names_of(response) == names


@pytest.mark.parametrize(
    ("filters", "names"),
    [
        pytest.param({"name": "editors"}, ["editors"], id="name"),
        pytest.param({"name": "edit"}, [], id="name-is-not-partial"),
        pytest.param({"name": "Editors"}, [], id="name-is-case-sensitive"),
        pytest.param({"active": "true"}, ["editors", "viewers"], id="active"),
        pytest.param({"active": "false"}, ["retired"], id="inactive"),
        pytest.param({"name": "retired", "active": "true"}, [], id="name-and-active"),
    ],
)
async def test_filters_the_roles(client, admin, filters, names):
    await create_roles("viewers", "editors")
    await create_role(name="retired", active=False)

    response = await client.get("/roles", params={**filters, "ordering": "name"}, headers=admin)

    assert names_of(response) == names


# Defeito do ticket 03b: `total_items` e `total_pages` contam todas as roles, ignorando os filtros.
# Estes são os únicos totais com filtro na suíte de `/roles`.
@pytest.mark.parametrize(
    ("filters", "totals"),
    [
        pytest.param({"name": "editors"}, (3, 2), id="name"),
        pytest.param({"active": "false"}, (3, 2), id="active"),
        pytest.param({"name": "nobody"}, (3, 2), id="no-match"),
    ],
)
async def test_totals_ignore_the_filters(client, admin, filters, totals):
    await create_roles("viewers", "editors")
    await create_role(name="retired", active=False)

    response = await client.get("/roles", params={**filters, "size": 2}, headers=admin)

    assert pagination_of(response) == (1, 2, *totals)


# Criação


async def test_creates_an_active_role_by_default(client, admin):
    response = await client.post("/roles", json={"name": "editors", "description": "Edits"}, headers=admin)

    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], "name": "editors", "description": "Edits", "active": True}
    assert as_json(await Role.get(id=body["id"])) == body


async def test_creates_an_inactive_role(client, admin):
    payload = {"name": "retired", "description": "Old", "active": False}

    response = await client.post("/roles", json=payload, headers=admin)

    assert response.status_code == 201
    assert response.json()["active"] is False
    assert await stored_roles() == [("retired", "Old", False)]


async def test_returns_409_when_creating_a_role_with_a_repeated_name(client, admin):
    await create_role(name="editors")

    response = await client.post("/roles", json={"name": "editors", "description": "Other"}, headers=admin)

    assert response.status_code == 409
    assert response.json() == NAME_ALREADY_EXISTS
    assert await stored_roles() == [("editors", "test role", True)]


# Busca


async def test_gets_a_role(client, admin):
    role = await create_role(name="editors", active=False)

    response = await client.get(f"/roles/{role.id}", headers=admin)

    assert response.status_code == 200
    assert response.json() == as_json(role)


async def test_returns_404_when_getting_an_unknown_role(client, admin):
    response = await client.get(f"/roles/{uuid.uuid4()}", headers=admin)

    assert response.status_code == 404
    assert response.json() == ROLE_NOT_FOUND


# Edição parcial


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"name": "writers"}, id="name"),
        pytest.param({"description": "New description"}, id="description"),
        pytest.param({"active": False}, id="active"),
        pytest.param({}, id="nothing"),
    ],
)
async def test_updates_only_the_fields_sent(client, admin, changes):
    role = await create_role(name="editors")
    expected = {**as_json(role), **changes}

    response = await client.patch(f"/roles/{role.id}", json=changes, headers=admin)

    assert response.status_code == 200
    assert response.json() == expected
    assert as_json(await Role.get(id=role.id)) == expected


async def test_accepts_an_update_that_keeps_the_same_name(client, admin):
    role = await create_role(name="editors")

    response = await client.patch(
        f"/roles/{role.id}", json={"name": "editors", "description": "Edits"}, headers=admin
    )

    assert response.status_code == 200
    assert response.json() == {**as_json(role), "description": "Edits"}


async def test_returns_409_when_renaming_a_role_to_a_name_in_use(client, admin):
    await create_role(name="editors")
    role = await create_role(name="viewers")

    response = await client.patch(
        f"/roles/{role.id}", json={"name": "editors", "description": "Other"}, headers=admin
    )

    assert response.status_code == 409
    assert response.json() == NAME_ALREADY_EXISTS
    assert await stored_roles() == [("editors", "test role", True), ("viewers", "test role", True)]


async def test_returns_404_when_updating_an_unknown_role(client, admin):
    response = await client.patch(f"/roles/{uuid.uuid4()}", json={"name": "editors"}, headers=admin)

    assert response.status_code == 404
    assert response.json() == ROLE_NOT_FOUND
    assert await stored_roles() == []


# Remoção


async def test_deletes_a_role(client, admin):
    role = await create_role(name="editors")
    await create_role(name="viewers")

    response = await client.delete(f"/roles/{role.id}", headers=admin)

    assert response.status_code == 204
    assert response.content == b""
    assert await stored_roles() == [("viewers", "test role", True)]


async def test_deletes_the_associations_of_a_role_but_keeps_the_users(client, admin):
    removed = await create_role(name="editors")
    kept = await create_role(name="viewers")
    first = await create_user(roles=[removed, kept])
    second = await create_user(roles=[removed])
    assert await count_associations() == 3

    response = await client.delete(f"/roles/{removed.id}", headers=admin)

    assert response.status_code == 204
    assert await count_associations() == 1
    for user, role_names in ((first, ["viewers"]), (second, [])):
        stored = await User.get(id=user.id).prefetch_related("roles")
        assert [role.name for role in stored.roles] == role_names


async def test_returns_404_when_deleting_an_unknown_role(client, admin):
    await create_role(name="editors")

    response = await client.delete(f"/roles/{uuid.uuid4()}", headers=admin)

    assert response.status_code == 404
    assert response.json() == ROLE_NOT_FOUND
    assert await stored_roles() == [("editors", "test role", True)]


# Acesso


@pytest.mark.parametrize(("method", "path", "payload"), ROUTES)
async def test_returns_401_without_a_token(client, method, path, payload):
    role = await create_role(name="editors")

    response = await client.request(method, path.format(id=role.id), json=payload)

    assert response.status_code == 401
    # Vem do HTTPBearer do FastAPI, por isso `detail` e não `message`.
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"
    assert await stored_roles() == [("editors", "test role", True)]


@pytest.mark.parametrize(("method", "path", "payload"), ROUTES)
async def test_returns_403_for_a_non_admin(client, method, path, payload):
    role = await create_role(name="editors")
    _, token = await create_user_with_token(client)

    response = await client.request(method, path.format(id=role.id), json=payload, headers=bearer(token))

    assert response.status_code == 403
    assert response.json() == {"message": "User not authorized"}
    assert await stored_roles() == [("editors", "test role", True)]

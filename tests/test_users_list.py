import pytest

from tests.helpers import bearer, create_admin_with_token, create_user

pytestmark = pytest.mark.anyio

# Defeito conhecido, a corrigir no ticket 03a: os itens vêm em `results`, e não em `result`.
ITEMS_FIELD = "results"


async def list_users(client, token, **params):
    response = await client.get("/users", params=params, headers=bearer(token))
    assert response.status_code == 200, f"list failed: {response.status_code} {response.text}"
    return response.json()


def full_names(body):
    return [user["full_name"] for user in body[ITEMS_FIELD]]


def pagination_of(body):
    return {key: value for key, value in body.items() if key != ITEMS_FIELD}


async def create_directory(client):
    """O admin que consulta e três usuários. A ordem de criação difere da alfabética, por nome e por e-mail."""
    _, token = await create_admin_with_token(client, full_name="Marta Admin", email="marta@example.com")
    await create_user(full_name="Zoe Silva", email="ana.z@example.com")
    await create_user(full_name="Alice Souza", email="carla@example.com", active=False)
    await create_user(full_name="Bruno SILVA", email="bruno@example.com")
    return token


async def test_lists_users_without_password_or_roles(client):
    admin, token = await create_admin_with_token(client)

    body = await list_users(client, token)

    assert body == {
        "page": 1,
        "size": 10,
        "total_items": 1,
        "total_pages": 1,
        ITEMS_FIELD: [
            {
                "id": admin.id,
                "full_name": admin.full_name,
                "email": admin.email,
                "active": True,
                "is_admin": True,
            }
        ],
    }


@pytest.mark.parametrize(
    "page, expected_names",
    [
        (1, ["Alice Souza", "Bruno SILVA", "Marta Admin"]),
        (2, ["Zoe Silva"]),
        (3, []),
    ],
)
async def test_paginates_the_list(client, page, expected_names):
    token = await create_directory(client)

    body = await list_users(client, token, page=page, size=3, ordering="full_name")

    assert full_names(body) == expected_names
    assert pagination_of(body) == {"page": page, "size": 3, "total_items": 4, "total_pages": 2}


@pytest.mark.parametrize("params", [{"page": 0}, {"size": 0}])
async def test_returns_422_for_a_page_or_size_below_one(client, params):
    _, token = await create_admin_with_token(client)

    response = await client.get("/users", params=params, headers=bearer(token))

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["query", *params]
    assert error["type"] == "greater_than_equal"


@pytest.mark.parametrize(
    "ordering, expected_names",
    [
        ("full_name", ["Alice Souza", "Bruno SILVA", "Marta Admin", "Zoe Silva"]),
        ("-full_name", ["Zoe Silva", "Marta Admin", "Bruno SILVA", "Alice Souza"]),
        ("email", ["Zoe Silva", "Bruno SILVA", "Alice Souza", "Marta Admin"]),
        ("-email", ["Marta Admin", "Alice Souza", "Bruno SILVA", "Zoe Silva"]),
    ],
)
async def test_orders_the_list(client, ordering, expected_names):
    token = await create_directory(client)

    body = await list_users(client, token, ordering=ordering)

    assert full_names(body) == expected_names


@pytest.mark.parametrize(
    "filters, expected_names",
    [
        ({"email": "bruno@example.com"}, ["Bruno SILVA"]),
        # O filtro de e-mail é por igualdade, não por trecho.
        ({"email": "bruno"}, []),
        ({"active": "true"}, ["Bruno SILVA", "Marta Admin", "Zoe Silva"]),
        ({"active": "false"}, ["Alice Souza"]),
        # O filtro de nome é por trecho e ignora maiúsculas e minúsculas.
        ({"full_name_contains": "silva"}, ["Bruno SILVA", "Zoe Silva"]),
        ({"full_name_contains": "silva", "email": "bruno@example.com"}, ["Bruno SILVA"]),
        ({"full_name_contains": "souza", "active": "true"}, []),
    ],
)
async def test_filters_the_list(client, filters, expected_names):
    token = await create_directory(client)

    body = await list_users(client, token, ordering="full_name", **filters)

    assert full_names(body) == expected_names


@pytest.mark.parametrize(
    "filters",
    [{"full_name_contains": "silva"}, {"full_name_contains": "nobody"}],
)
async def test_totals_ignore_the_filters(client, filters):
    token = await create_directory(client)

    body = await list_users(client, token, size=3, **filters)

    # Defeito conhecido, a corrigir no ticket 03b: os totais contam todos os usuários,
    # e não só os que atendem ao filtro.
    assert pagination_of(body) == {"page": 1, "size": 3, "total_items": 4, "total_pages": 2}

"""Regras do RoleService, chamado sem HTTP contra o banco de teste."""

import uuid

import pytest

from src.modules.role.exceptions import RoleNameAlreadyExistsException, RoleNotFoundException
from src.modules.role.models import Role
from src.modules.role.schemas import RoleCreateSchema, RoleUpdateSchema
from src.modules.role.service import RoleService
from tests.helpers import create_role

pytestmark = pytest.mark.anyio


@pytest.fixture
def service(database):
    return RoleService()


async def stored_roles() -> list[tuple[str, str, bool]]:
    return await Role.all().order_by("name").values_list("name", "description", "active")


# Criação


async def test_creates_a_role(service):
    role = await service.create_role(RoleCreateSchema(name="editors", description="Edits"))

    assert (role.name, role.description, role.active) == ("editors", "Edits", True)
    assert await stored_roles() == [("editors", "Edits", True)]


async def test_does_not_create_a_role_with_a_name_in_use(service):
    await create_role(name="editors")

    with pytest.raises(RoleNameAlreadyExistsException):
        await service.create_role(RoleCreateSchema(name="editors", description="Other"))

    assert await stored_roles() == [("editors", "test role", True)]


# Busca


async def test_gets_a_role(service):
    await create_role(name="viewers")
    expected = await create_role(name="editors")

    role = await service.get_role(expected.id)

    assert (role.id, role.name) == (expected.id, "editors")


async def test_does_not_find_an_unknown_role(service):
    await create_role(name="editors")

    with pytest.raises(RoleNotFoundException):
        await service.get_role(uuid.uuid4())


# Atualização parcial


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        pytest.param({"name": "writers"}, ("writers", "test role", True), id="name"),
        pytest.param({"description": "Edits"}, ("editors", "Edits", True), id="description"),
        pytest.param({"active": False}, ("editors", "test role", False), id="active"),
        pytest.param({}, ("editors", "test role", True), id="nothing"),
    ],
)
async def test_updates_only_the_fields_sent(service, changes, expected):
    role = await create_role(name="editors")

    updated = await service.update_role(role.id, RoleUpdateSchema(**changes))

    assert (updated.name, updated.description, updated.active) == expected
    assert await stored_roles() == [expected]


async def test_updates_a_role_keeping_its_own_name(service):
    role = await create_role(name="editors")

    await service.update_role(role.id, RoleUpdateSchema(name="editors", description="Edits"))

    assert await stored_roles() == [("editors", "Edits", True)]


async def test_does_not_rename_a_role_to_a_name_in_use(service):
    await create_role(name="editors")
    role = await create_role(name="viewers")

    with pytest.raises(RoleNameAlreadyExistsException):
        await service.update_role(role.id, RoleUpdateSchema(name="editors", description="Other"))

    assert await stored_roles() == [("editors", "test role", True), ("viewers", "test role", True)]


async def test_does_not_update_an_unknown_role(service):
    await create_role(name="viewers")

    # O nome em uso mostra que a existência é verificada antes da unicidade.
    with pytest.raises(RoleNotFoundException):
        await service.update_role(uuid.uuid4(), RoleUpdateSchema(name="viewers"))

    assert await stored_roles() == [("viewers", "test role", True)]


# Remoção


async def test_deletes_only_the_role_asked_for(service):
    role = await create_role(name="editors")
    await create_role(name="viewers")

    await service.delete_role(role.id)

    assert await stored_roles() == [("viewers", "test role", True)]


async def test_does_not_delete_an_unknown_role(service):
    await create_role(name="editors")

    with pytest.raises(RoleNotFoundException):
        await service.delete_role(uuid.uuid4())

    assert await stored_roles() == [("editors", "test role", True)]


# Listagem


def names_and_totals(page) -> tuple[list[str], int, int]:
    return [role.name for role in page.result], page.total_items, page.total_pages


@pytest.fixture
async def three_roles(service):
    await create_role(name="viewers")
    await create_role(name="editors")
    await create_role(name="retired", active=False)


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        pytest.param({}, (["editors", "retired", "viewers"], 3, 1), id="no-filter"),
        pytest.param({"name": "editors"}, (["editors"], 1, 1), id="name"),
        pytest.param({"name": "edit"}, ([], 0, 0), id="name-is-not-partial"),
        pytest.param({"name": ""}, (["editors", "retired", "viewers"], 3, 1), id="empty-name"),
        pytest.param({"active": True}, (["editors", "viewers"], 2, 1), id="active"),
        pytest.param({"active": False}, (["retired"], 1, 1), id="inactive"),
        pytest.param({"name": "retired", "active": False}, (["retired"], 1, 1), id="name-and-active"),
        pytest.param({"name": "retired", "active": True}, ([], 0, 0), id="name-and-active-exclude"),
        pytest.param({"active": True, "size": 1, "page": 2}, (["viewers"], 2, 2), id="filtered-second-page"),
    ],
)
async def test_lists_the_filtered_roles_and_their_totals(service, three_roles, arguments, expected):
    page = await service.list_roles(**{"page": 1, "size": 10, "ordering": "name", **arguments})

    assert names_and_totals(page) == expected


@pytest.mark.parametrize(
    ("ordering", "names"),
    [("name", ["editors", "retired", "viewers"]), ("-name", ["viewers", "retired", "editors"])],
)
async def test_lists_the_roles_in_the_requested_order(service, three_roles, ordering, names):
    page = await service.list_roles(page=1, size=10, ordering=ordering)

    assert [role.name for role in page.result] == names

"""Busca de roles por ids no RoleService, usada por outros módulos."""

import uuid

import pytest

from src.modules.role.exceptions import RoleNotFoundException
from src.modules.role.service import RoleService
from tests.helpers import create_role

pytestmark = pytest.mark.anyio


@pytest.fixture
def service(database):
    return RoleService()


async def test_gets_the_roles_of_the_ids_asked_for_active_or_not(service):
    editors = await create_role(name="editors")
    retired = await create_role(name="retired", active=False)
    await create_role(name="viewers")

    roles = await service.get_roles_by_ids([editors.id, retired.id, editors.id])

    assert sorted(role.name for role in roles) == ["editors", "retired"]


async def test_gets_no_roles_for_no_ids(service):
    await create_role(name="editors")

    assert await service.get_roles_by_ids([]) == []


async def test_does_not_get_roles_when_one_of_the_ids_is_unknown(service):
    editors = await create_role(name="editors")

    with pytest.raises(RoleNotFoundException):
        await service.get_roles_by_ids([editors.id, uuid.uuid4()])

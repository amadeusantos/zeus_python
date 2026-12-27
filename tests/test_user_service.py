"""Regras do UserService, chamado sem HTTP contra o banco de teste."""

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import pytest
from argon2 import PasswordHasher
from asyncpg.exceptions import RaiseError  # type: ignore[import-untyped]  # o pacote não publica tipos
from tortoise.connection import get_connection

from src.modules.role.exceptions import RoleNotFoundException
from src.modules.role.service import RoleService
from src.modules.user.exceptions import UserEmailAlreadyExistsException, UserNotFoundException
from src.modules.user.models import User
from src.modules.user.schemas import UserCreateSchema, UserUpdateSchema
from src.modules.user.service import UserService
from tests.helpers import DEFAULT_PASSWORD, create_role, create_user

pytestmark = pytest.mark.anyio


@pytest.fixture
def service(database):
    return UserService(RoleService())


def new_user(**overrides) -> UserCreateSchema:
    data = {"full_name": "Jane Doe", "email": "jane@example.com", "password": DEFAULT_PASSWORD, **overrides}
    return UserCreateSchema(**data)


async def stored_users() -> list[tuple[str, str, bool, bool]]:
    return await User.all().order_by("email").values_list("full_name", "email", "active", "is_admin")


async def stored_role_names(user_id) -> list[str]:
    user = await User.get(id=user_id).prefetch_related("roles")
    return sorted(role.name for role in user.roles)


# Criação


async def test_creates_a_user_with_roles(service):
    editors = await create_role(name="editors")
    retired = await create_role(name="retired", active=False)

    user = await service.create_user(new_user(role_ids=[editors.id, retired.id]))

    assert sorted(role.name for role in user.roles) == ["editors", "retired"]
    assert await stored_users() == [("Jane Doe", "jane@example.com", True, False)]
    assert await stored_role_names(user.id) == ["editors", "retired"]


async def test_stores_the_password_only_as_a_verifiable_hash(service):
    user = await service.create_user(new_user())

    stored = (await User.get(id=user.id)).password

    assert DEFAULT_PASSWORD not in stored
    assert PasswordHasher().verify(stored, DEFAULT_PASSWORD)


async def test_does_not_create_a_user_with_an_email_in_use(service):
    await create_user(email="jane@example.com", full_name="First Jane")

    with pytest.raises(UserEmailAlreadyExistsException):
        # A role desconhecida mostra que o e-mail é verificado antes das roles.
        await service.create_user(new_user(role_ids=[uuid.uuid4()]))

    assert await stored_users() == [("First Jane", "jane@example.com", True, False)]


async def test_does_not_create_a_user_with_an_unknown_role(service):
    editors = await create_role(name="editors")

    with pytest.raises(RoleNotFoundException):
        await service.create_user(new_user(role_ids=[editors.id, uuid.uuid4()]))

    assert await stored_users() == []


# Busca


async def test_gets_a_user_with_roles(service):
    await create_user()
    expected = await create_user(roles=[await create_role(name="editors")])

    user = await service.get_user(uuid.UUID(expected.id))

    assert (str(user.id), user.email) == (expected.id, expected.email)
    assert [role.name for role in user.roles] == ["editors"]


async def test_does_not_find_an_unknown_user(service):
    await create_user()

    with pytest.raises(UserNotFoundException):
        await service.get_user(uuid.uuid4())


# Atualização parcial


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        pytest.param({"full_name": "Jane Roe"}, ("Jane Roe", "jane@example.com", True, False), id="full-name"),
        pytest.param({"email": "new@example.com"}, ("Jane Doe", "new@example.com", True, False), id="email"),
        pytest.param({"active": False}, ("Jane Doe", "jane@example.com", False, False), id="active"),
        pytest.param({"is_admin": True}, ("Jane Doe", "jane@example.com", True, True), id="is-admin"),
        pytest.param({}, ("Jane Doe", "jane@example.com", True, False), id="nothing"),
    ],
)
async def test_updates_only_the_fields_sent(service, changes, expected):
    created = await create_user(full_name="Jane Doe", email="jane@example.com", roles=[await create_role()])
    before = await User.get(id=created.id)

    user = await service.update_user(before.id, UserUpdateSchema(**changes))

    assert (user.full_name, user.email, user.active, user.is_admin) == expected
    assert await stored_users() == [expected]
    assert (await User.get(id=created.id)).password == before.password
    assert len(user.roles) == 1


async def test_updates_a_user_keeping_its_own_email(service):
    created = await create_user(email="jane@example.com")

    await service.update_user(uuid.UUID(created.id), UserUpdateSchema(email="jane@example.com", full_name="Jane Roe"))

    assert await stored_users() == [("Jane Roe", "jane@example.com", True, False)]


async def test_does_not_change_the_email_to_one_in_use(service):
    await create_user(email="other@example.com", full_name="Other")
    created = await create_user(
        email="jane@example.com", full_name="Jane Doe", roles=[await create_role(name="editors")]
    )
    changes = UserUpdateSchema(email="other@example.com", full_name="Jane Roe", role_ids=[uuid.uuid4()])

    with pytest.raises(UserEmailAlreadyExistsException):
        await service.update_user(uuid.UUID(created.id), changes)

    assert await stored_users() == [
        ("Jane Doe", "jane@example.com", True, False),
        ("Other", "other@example.com", True, False),
    ]
    assert await stored_role_names(created.id) == ["editors"]


async def test_does_not_update_an_unknown_user(service):
    await create_user(email="other@example.com")

    # O e-mail em uso mostra que a existência é verificada antes da unicidade.
    with pytest.raises(UserNotFoundException):
        await service.update_user(uuid.uuid4(), UserUpdateSchema(email="other@example.com"))


# Sincronização de roles


@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        pytest.param(["kept", "added"], ["added", "kept"], id="replace"),
        pytest.param([], [], id="empty"),
        pytest.param(None, ["kept", "removed"], id="none"),
    ],
)
async def test_synchronizes_the_roles(service, chosen, expected):
    roles = {name: await create_role(name=name) for name in ("kept", "removed", "added")}
    created = await create_user(roles=[roles["kept"], roles["removed"]])
    role_ids = None if chosen is None else [roles[name].id for name in chosen]

    user = await service.update_user(uuid.UUID(created.id), UserUpdateSchema(role_ids=role_ids))

    assert sorted(role.name for role in user.roles) == expected
    assert await stored_role_names(created.id) == expected


async def test_does_not_update_a_user_with_an_unknown_role(service):
    editors = await create_role(name="editors")
    created = await create_user(full_name="Jane Doe", email="jane@example.com", roles=[editors])
    changes = UserUpdateSchema(full_name="Jane Roe", role_ids=[uuid.uuid4()])

    with pytest.raises(RoleNotFoundException):
        await service.update_user(uuid.UUID(created.id), changes)

    assert await stored_users() == [("Jane Doe", "jane@example.com", True, False)]
    assert await stored_role_names(created.id) == ["editors"]


# Remoção


async def test_deletes_only_the_user_asked_for(service):
    kept = await create_user()
    removed = await create_user(roles=[await create_role()])

    await service.delete_user(uuid.UUID(removed.id))

    assert await User.all().values_list("email", flat=True) == [kept.email]


async def test_does_not_delete_an_unknown_user(service):
    kept = await create_user()

    with pytest.raises(UserNotFoundException):
        await service.delete_user(uuid.uuid4())

    assert await User.all().values_list("email", flat=True) == [kept.email]


# Listagem


def names_and_totals(page) -> tuple[list[str], int, int]:
    return [user.full_name for user in page.result], page.total_items, page.total_pages


@pytest.fixture
async def three_users(service):
    await create_user(full_name="Zoe Silva", email="ana@example.com")
    await create_user(full_name="Alice Souza", email="carla@example.com", active=False)
    await create_user(full_name="Bruno SILVA", email="bruno@example.com")


EVERYONE = ["Alice Souza", "Bruno SILVA", "Zoe Silva"]


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        pytest.param({}, (EVERYONE, 3, 1), id="no-filter"),
        pytest.param({"email": "bruno@example.com"}, (["Bruno SILVA"], 1, 1), id="email"),
        pytest.param({"email": "bruno"}, ([], 0, 0), id="email-is-not-partial"),
        pytest.param({"email": "", "full_name_contains": ""}, (EVERYONE, 3, 1), id="empty-texts"),
        pytest.param({"active": True}, (["Bruno SILVA", "Zoe Silva"], 2, 1), id="active"),
        pytest.param({"active": False}, (["Alice Souza"], 1, 1), id="inactive"),
        pytest.param({"full_name_contains": "silva"}, (["Bruno SILVA", "Zoe Silva"], 2, 1), id="name-part"),
        pytest.param({"full_name_contains": "souza", "active": True}, ([], 0, 0), id="filters-combine"),
        pytest.param({"active": True, "size": 1, "page": 2}, (["Zoe Silva"], 2, 2), id="filtered-second-page"),
    ],
)
async def test_lists_the_filtered_users_and_their_totals(service, three_users, arguments, expected):
    page = await service.list_users(**{"page": 1, "size": 10, "ordering": "full_name", **arguments})

    assert names_and_totals(page) == expected


@pytest.mark.parametrize(
    ("ordering", "names"),
    [
        ("email", ["Zoe Silva", "Bruno SILVA", "Alice Souza"]),
        ("-email", ["Alice Souza", "Bruno SILVA", "Zoe Silva"]),
    ],
)
async def test_lists_the_users_in_the_requested_order(service, three_users, ordering, names):
    page = await service.list_users(page=1, size=10, ordering=ordering)

    assert [user.full_name for user in page.result] == names


# Atomicidade


@asynccontextmanager
async def failing_role_sync():
    """Faz o banco recusar vínculos novos em `user_roles`, como numa falha no meio da sincronização."""
    database = get_connection("default")
    await database.execute_script(
        """
        CREATE FUNCTION fail_user_roles_insert() RETURNS trigger LANGUAGE plpgsql
        AS $$ BEGIN RAISE EXCEPTION 'forced user_roles failure'; END $$;
        CREATE TRIGGER fail_user_roles_insert BEFORE INSERT ON user_roles
        FOR EACH ROW EXECUTE FUNCTION fail_user_roles_insert();
        """
    )
    try:
        yield
    finally:
        await database.execute_script(
            """
            DROP TRIGGER fail_user_roles_insert ON user_roles;
            DROP FUNCTION fail_user_roles_insert();
            """
        )


async def test_creates_nothing_when_the_role_sync_fails(service):
    editors = await create_role(name="editors")

    async with failing_role_sync():
        with pytest.raises(RaiseError, match="forced user_roles failure"):
            await service.create_user(new_user(role_ids=[editors.id]))

    assert await stored_users() == []


async def test_changes_neither_fields_nor_roles_when_the_role_sync_fails(service):
    editors = await create_role(name="editors")
    viewers = await create_role(name="viewers")
    created = await create_user(full_name="Jane Doe", email="jane@example.com", roles=[editors])
    changes = UserUpdateSchema(full_name="Jane Roe", email="new@example.com", role_ids=[viewers.id])

    async with failing_role_sync():
        with pytest.raises(RaiseError, match="forced user_roles failure"):
            await service.update_user(uuid.UUID(created.id), changes)

    assert await stored_users() == [("Jane Doe", "jane@example.com", True, False)]
    assert await stored_role_names(created.id) == ["editors"]


# Timestamps

LONG_AGO = datetime(2000, 1, 1, tzinfo=timezone.utc)


async def test_fills_the_timestamps_of_a_created_user(service):
    before = datetime.now(timezone.utc)

    created = await service.create_user(new_user())

    after = datetime.now(timezone.utc)
    stored = await User.get(id=created.id)
    assert before <= stored.created_at <= after
    assert before <= stored.updated_at <= after
    assert (created.created_at, created.updated_at) == (stored.created_at, stored.updated_at)


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"full_name": "Jane Roe"}, id="field"),
        pytest.param({"role_ids": []}, id="only-role-ids"),
        pytest.param({}, id="nothing"),
    ],
)
async def test_moves_only_updated_at_when_a_user_is_updated(service, changes):
    created = await create_user()
    await User.filter(id=created.id).update(created_at=LONG_AGO, updated_at=LONG_AGO)
    before = datetime.now(timezone.utc)

    updated = await service.update_user(uuid.UUID(created.id), UserUpdateSchema(**changes))

    stored = await User.get(id=created.id)
    assert stored.created_at == LONG_AGO
    assert before <= stored.updated_at <= datetime.now(timezone.utc)
    assert (updated.created_at, updated.updated_at) == (stored.created_at, stored.updated_at)

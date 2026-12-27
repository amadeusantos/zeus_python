import secrets
import uuid
from dataclasses import dataclass

from argon2 import PasswordHasher
from httpx import AsyncClient

from src.config import envSettings
from src.infrastructure.persistence.tortoise_orm.models import User
from src.modules.role.models import Role


def _generate_password() -> str:
    # Gerada a cada execução; o prefixo atende à política de senha da API.
    return f"Aa1!{secrets.token_urlsafe(12)}"


DEFAULT_PASSWORD = _generate_password()
WRONG_PASSWORD = _generate_password()


@dataclass
class CreatedUser:
    id: str
    email: str
    password: str
    full_name: str


async def create_role(name: str | None = None, active: bool = True) -> Role:
    return await Role.create(name=name or f"role-{uuid.uuid4()}", description="test role", active=active)


async def create_user(
    *,
    email: str | None = None,
    password: str = DEFAULT_PASSWORD,
    full_name: str = "Test User",
    active: bool = True,
    is_admin: bool = False,
    roles: list[Role] | None = None,
) -> CreatedUser:
    password_hasher = PasswordHasher(salt_len=envSettings.ARGON2_SALT_LENGTH)
    user = await User.create(
        email=email or f"{uuid.uuid4()}@example.com",
        password=password_hasher.hash(password),
        full_name=full_name,
        active=active,
        is_admin=is_admin,
    )
    if roles:
        await user.roles.add(*roles)
    return CreatedUser(id=str(user.id), email=user.email, password=password, full_name=full_name)


async def create_admin(**overrides) -> CreatedUser:
    return await create_user(**overrides, is_admin=True)


async def login(client: AsyncClient, email: str, password: str) -> str:
    response = await client.post("/auth/authenticate", json={"email": email, "password": password})
    assert response.status_code == 200, f"login failed: {response.status_code} {response.text}"
    return response.json()["access_token"]


async def create_user_with_token(client: AsyncClient, **overrides) -> tuple[CreatedUser, str]:
    user = await create_user(**overrides)
    return user, await login(client, user.email, user.password)


async def create_admin_with_token(client: AsyncClient, **overrides) -> tuple[CreatedUser, str]:
    user = await create_admin(**overrides)
    return user, await login(client, user.email, user.password)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def deactivate_user(user_id: str) -> None:
    await User.filter(id=user_id).update(active=False)


async def remove_user(user_id: str) -> None:
    await User.filter(id=user_id).delete()

from typing import Any
from uuid import UUID

from tortoise.transactions import in_transaction

from src.common.pagination import pagination
from src.common.schemas import PaginationSchema
from src.modules.auth.password import hash_password
from src.modules.role.models import Role
from src.modules.role.service import RoleService

from .exceptions import UserEmailAlreadyExistsException, UserNotFoundException
from .models import User
from .schemas import UserCreateSchema, UserUpdateSchema


class UserService:
    def __init__(self, role_service: RoleService):
        self._role_service = role_service

    async def list_users(
        self,
        page: int,
        size: int,
        ordering: str | None = None,
        email: str | None = None,
        active: bool | None = None,
        full_name_contains: str | None = None,
    ) -> PaginationSchema:
        filters: dict[str, Any] = {}

        if email:
            filters["email"] = email

        if active is not None:
            filters["active"] = active

        if full_name_contains:
            filters["full_name__icontains"] = full_name_contains

        orderings = [ordering] if ordering else []
        return await pagination(User, page, size, orderings, filters)

    async def create_user(self, data: UserCreateSchema) -> User:
        await self._ensure_email_is_free(data.email)
        roles = await self._role_service.get_roles_by_ids(data.role_ids)

        fields = data.model_dump(exclude={"role_ids"})
        fields["password"] = await hash_password(data.password)

        # Validações e hash ficam fora: a transação não segura uma conexão do pool durante o Argon2.
        async with in_transaction():
            user = await User.create(**fields)
            await self._sync_roles(user, roles)
        return await self.get_user(user.id)

    async def get_user(self, user_id: UUID) -> User:
        user = await User.get_or_none(id=user_id).prefetch_related("roles")
        if not user:
            raise UserNotFoundException()
        return user

    async def find_user_by_email(self, email: str) -> User | None:
        return await User.get_or_none(email=email)

    async def update_user(self, user_id: UUID, data: UserUpdateSchema) -> User:
        user = await self.get_user(user_id)
        if data.email and user.email != data.email:
            await self._ensure_email_is_free(data.email)
        roles = None
        if data.role_ids is not None:
            roles = await self._role_service.get_roles_by_ids(data.role_ids)

        await user.update_from_dict(data.model_dump(exclude_unset=True, exclude={"role_ids"}))
        async with in_transaction():
            await user.save()
            if roles is not None:
                await self._sync_roles(user, roles)
        return await self.get_user(user.id)

    async def delete_user(self, user_id: UUID) -> None:
        user = await self.get_user(user_id)
        await user.delete()

    async def _ensure_email_is_free(self, email: str) -> None:
        if await User.filter(email=email).exists():
            raise UserEmailAlreadyExistsException()

    async def _sync_roles(self, user: User, roles: list[Role]) -> None:
        await user.roles.clear()
        if roles:
            await user.roles.add(*roles)

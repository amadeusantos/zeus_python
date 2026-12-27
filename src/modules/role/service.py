from typing import Any
from uuid import UUID

from src.common.pagination import pagination
from src.common.schemas import PaginationSchema

from .exceptions import RoleNameAlreadyExistsException, RoleNotFoundException
from .models import Role
from .schemas import RoleCreateSchema, RoleUpdateSchema


class RoleService:
    async def list_roles(
        self,
        page: int,
        size: int,
        ordering: str | None = None,
        name: str | None = None,
        active: bool | None = None,
    ) -> PaginationSchema:
        filters: dict[str, Any] = {}

        if name:
            filters["name"] = name

        if active is not None:
            filters["active"] = active

        orderings = [ordering] if ordering else []
        return await pagination(Role, page, size, orderings, filters)

    async def create_role(self, data: RoleCreateSchema) -> Role:
        await self._ensure_name_is_free(data.name)
        return await Role.create(**data.model_dump())

    async def get_role(self, role_id: UUID) -> Role:
        role = await Role.get_or_none(id=role_id)
        if not role:
            raise RoleNotFoundException()
        return role

    async def get_roles_by_ids(self, role_ids: list[UUID]) -> list[Role]:
        """Busca as roles pedidas, ativas ou não, e falha se alguma não existir."""
        unique_ids = set(role_ids)
        roles = await Role.filter(id__in=unique_ids)
        if len(roles) != len(unique_ids):
            raise RoleNotFoundException()
        return roles

    async def update_role(self, role_id: UUID, data: RoleUpdateSchema) -> Role:
        role = await self.get_role(role_id)
        if data.name and role.name != data.name:
            await self._ensure_name_is_free(data.name)
        await role.update_from_dict(data.model_dump(exclude_unset=True))
        await role.save()
        return role

    async def delete_role(self, role_id: UUID) -> None:
        role = await self.get_role(role_id)
        await role.delete()

    async def _ensure_name_is_free(self, name: str) -> None:
        if await Role.filter(name=name).exists():
            raise RoleNameAlreadyExistsException()

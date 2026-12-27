from uuid import UUID
from typing import List
from src.infrastructure.persistence.tortoise_orm.models import User
from src.modules.role.exceptions import RoleNotFoundException
from src.modules.role.models import Role

async def get_roles(role_ids: List[UUID]) -> List[Role]:
    """Busca as roles pedidas, ativas ou não, e falha se alguma não existir."""
    unique_ids = set(role_ids)
    roles = await Role.filter(id__in=unique_ids)
    if len(roles) != len(unique_ids):
        raise RoleNotFoundException()
    return roles

async def sync_roles(user: User, roles: List[Role]):
    await user.roles.clear()
    if roles:
        await user.roles.add(*roles)

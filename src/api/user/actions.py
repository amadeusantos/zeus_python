from typing import List
from src.modules.user.models import User
from src.modules.role.models import Role

async def sync_roles(user: User, roles: List[Role]):
    await user.roles.clear()
    if roles:
        await user.roles.add(*roles)

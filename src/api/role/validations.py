from src.modules.role.exceptions import RoleNameAlreadyExistsException
from src.modules.role.models import Role


async def validate_name(name: str):
    if await Role.filter(name=name).exists():
        raise RoleNameAlreadyExistsException()
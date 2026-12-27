"""Cria o admin inicial de um banco novo."""

from tortoise.exceptions import IntegrityError

from src.modules.role.service import RoleService
from src.modules.user.exceptions import UserEmailAlreadyExistsException
from src.modules.user.schemas import UserCreateSchema
from src.modules.user.service import UserService

ADMIN_FULL_NAME = "Admin"


class AdminEmailInUseError(Exception):
    """O e-mail já é de um usuário que não é um admin ativo."""


async def create_admin(email: str, password: str) -> bool:
    """Cria o admin, com o ORM já aberto.

    Retorna `False`, sem alterar nada, se o e-mail já for de um admin ativo. Levanta
    `pydantic.ValidationError` para e-mail ou senha recusados e `AdminEmailInUseError` se o e-mail
    for de outro usuário.
    """
    data = UserCreateSchema(full_name=ADMIN_FULL_NAME, email=email, password=password, is_admin=True)
    service = UserService(RoleService())
    try:
        await service.create_user(data)
    # `IntegrityError` é outra execução que criou o mesmo e-mail depois da verificação do service.
    except (UserEmailAlreadyExistsException, IntegrityError) as exc:
        existing = await service.find_user_by_email(data.email)
        if existing is None:
            raise
        if existing.is_admin and existing.active:
            return False
        raise AdminEmailInUseError() from exc
    return True

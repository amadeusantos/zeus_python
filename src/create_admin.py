"""Cria o admin inicial de um banco novo: `python -m src.create_admin`."""

import asyncio
import sys

from asyncpg.exceptions import (  # type: ignore[import-untyped]  # o pacote não publica tipos
    InvalidAuthorizationSpecificationError,
    UndefinedColumnError,
    UndefinedTableError,
)
from pydantic import ValidationError
from tortoise import Tortoise
from tortoise.exceptions import DBConnectionError, IntegrityError, OperationalError


def _describe(error: ValidationError, names: dict[str, str] | None = None) -> str:
    """Campo e motivo de cada erro, sem o valor recebido, que pode ser uma senha."""
    lines = []
    for detail in error.errors(include_input=False, include_url=False):
        field = str(detail["loc"][0])
        lines.append(f"{(names or {}).get(field, field)}: {detail['msg']}")
    return "\n".join(lines)


# A configuração é lida no import: um valor ausente ou inválido é explicado aqui.
try:
    from src.config import envSettings
except ValidationError as exc:
    sys.exit(f"Configuração inválida.\n{_describe(exc)}")

from src.database import TORTOISE_ORM
from src.modules.role.service import RoleService
from src.modules.user.exceptions import UserEmailAlreadyExistsException
from src.modules.user.schemas import UserCreateSchema
from src.modules.user.service import UserService

ADMIN_FULL_NAME = "Admin"
VARIABLE_NAMES = {"email": "ADMIN_EMAIL", "password": "ADMIN_PASSWORD"}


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


async def _create_admin_with_orm(email: str, password: str) -> bool:
    try:
        await Tortoise.init(config=TORTOISE_ORM)
        return await create_admin(email, password)
    finally:
        await Tortoise.close_connections()


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def main() -> int:
    """Lê as variáveis, executa a regra e devolve o código de saída."""
    email = envSettings.ADMIN_EMAIL or ""
    secret = envSettings.ADMIN_PASSWORD
    password = secret.get_secret_value() if secret else ""

    missing = [name for name, value in (("ADMIN_EMAIL", email), ("ADMIN_PASSWORD", password)) if not value]
    if missing:
        return _fail(f"Defina {' e '.join(missing)} no ambiente ou no .env.")

    try:
        created = asyncio.run(_create_admin_with_orm(email, password))
    except ValidationError as exc:
        return _fail(f"Admin não criado.\n{_describe(exc, VARIABLE_NAMES)}")
    except AdminEmailInUseError:
        return _fail(f"Admin não criado: {email} já é de um usuário que não é um admin ativo. Nada foi alterado.")
    except OperationalError as exc:
        if not isinstance(exc.__cause__, (UndefinedTableError, UndefinedColumnError)):
            raise
        return _fail(
            "O banco não está com o schema atual. Aplique as migrations antes: "
            "tortoise -c src.database.TORTOISE_ORM migrate"
        )
    except (OSError, DBConnectionError, InvalidAuthorizationSpecificationError) as exc:
        return _fail(f"Não foi possível conectar ao banco de DATABASE_URL: {exc}")

    if created:
        print(f"Admin criado: {email}")
    else:
        print(f"Já existe um admin ativo com o e-mail {email}; nada foi alterado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Dependências de autenticação que as rotas declaram.

São todas assíncronas: o FastAPI despacharia uma síncrona para o threadpool a cada requisição.
"""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .exceptions import ForbiddenException
from .schemas import UserPrincipal
from .service import AuthService

# Sem `Authorization: Bearer`, ele mesmo responde 401 `Not authenticated` com `WWW-Authenticate`.
bearer_scheme = HTTPBearer()


async def get_auth_service() -> AuthService:
    return AuthService()


AuthServiceDependency = Annotated[AuthService, Depends(get_auth_service)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    service: AuthServiceDependency,
) -> UserPrincipal:
    return await service.get_user_principal(credentials.credentials)


async def require_admin(user: Annotated[UserPrincipal, Depends(get_current_user)]) -> UserPrincipal:
    if not user.is_admin:
        raise ForbiddenException()
    return user

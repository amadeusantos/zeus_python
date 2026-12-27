from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Path, Query, Depends
from starlette import status

from src.api.authentication import Authorization
from src.common.schemas import PaginationSchema, UserMinimalSchema, ordering_by
from src.modules.role.router import RoleServiceDependency
from src.modules.auth.schemas import UserPrincipal
from .schemas import UserSchema, UserCreateSchema, UserUpdateSchema
from .service import UserService

router = APIRouter(prefix="/users", tags=["users"])


# Assíncrona para o FastAPI não a despachar para o threadpool.
async def get_user_service(role_service: RoleServiceDependency) -> UserService:
    return UserService(role_service)


UserServiceDependency = Annotated[UserService, Depends(get_user_service)]
# O nome público do parâmetro continua `id`; o alias evita esconder o `id` embutido do Python.
UserId = Annotated[UUID, Path(alias="id")]


@router.post("", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreateSchema,
    service: UserServiceDependency,
    _: UserPrincipal = Depends(Authorization(is_admin=True)),
):
    return await service.create_user(user_data)


@router.get("", response_model=PaginationSchema[UserMinimalSchema])
async def get_users(
    service: UserServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = 10,
    ordering: Annotated[
        Optional[str], Query(), ordering_by(UserMinimalSchema)
    ] = None,
    email: Annotated[Optional[str], Query()] = None,
    active: Annotated[Optional[bool], Query()] = None,
    full_name_contains: Annotated[Optional[str], Query()] = None,
    _: UserPrincipal = Depends(Authorization(is_admin=True)),
):
    return await service.list_users(page, size, ordering, email, active, full_name_contains)


@router.get("/{id}", response_model=UserSchema)
async def get_user(
    user_id: UserId, service: UserServiceDependency, _: UserPrincipal = Depends(Authorization(is_admin=True))
):
    return await service.get_user(user_id)


@router.patch("/{id}", response_model=UserSchema)
async def update_user(
    user_id: UserId,
    user_data: UserUpdateSchema,
    service: UserServiceDependency,
    _: UserPrincipal = Depends(Authorization(is_admin=True)),
):
    return await service.update_user(user_id, user_data)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UserId, service: UserServiceDependency, _: UserPrincipal = Depends(Authorization(is_admin=True))
):
    await service.delete_user(user_id)
    return None

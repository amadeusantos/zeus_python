from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Path, Query, Depends
from starlette import status

from src.api.authentication import Authorization
from src.common.schemas import PaginationSchema, ordering_by
from src.modules.auth.schemas import UserPrincipal
from .schemas import RoleSchema, RoleCreateSchema, RoleUpdateSchema
from .service import RoleService

router = APIRouter(prefix="/roles", tags=["roles"])


# Assíncrona para o FastAPI não a despachar para o threadpool, como faria com `Depends(RoleService)`.
async def get_role_service() -> RoleService:
    return RoleService()


RoleServiceDependency = Annotated[RoleService, Depends(get_role_service)]
# O nome público do parâmetro continua `id`; o alias evita esconder o `id` embutido do Python.
RoleId = Annotated[UUID, Path(alias="id")]


@router.post("", response_model=RoleSchema, status_code=status.HTTP_201_CREATED)
async def create_role(
    role_data: RoleCreateSchema,
    service: RoleServiceDependency,
    _: UserPrincipal = Depends(Authorization(is_admin=True)),
):
    return await service.create_role(role_data)


@router.get("", response_model=PaginationSchema[RoleSchema])
async def get_roles(
    service: RoleServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = 10,
    ordering: Annotated[
        Optional[str], Query(), ordering_by(RoleSchema)
    ] = None,
    name: Annotated[Optional[str], Query()] = None,
    active: Annotated[Optional[bool], Query()] = None,
    _: UserPrincipal = Depends(Authorization(is_admin=True)),
):
    return await service.list_roles(page, size, ordering, name, active)


@router.get("/{id}", response_model=RoleSchema)
async def get_role(
    role_id: RoleId, service: RoleServiceDependency, _: UserPrincipal = Depends(Authorization(is_admin=True))
):
    return await service.get_role(role_id)


@router.patch("/{id}", response_model=RoleSchema)
async def update_role(
    role_id: RoleId,
    role_data: RoleUpdateSchema,
    service: RoleServiceDependency,
    _: UserPrincipal = Depends(Authorization(is_admin=True)),
):
    return await service.update_role(role_id, role_data)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: RoleId, service: RoleServiceDependency, _: UserPrincipal = Depends(Authorization(is_admin=True))
):
    await service.delete_role(role_id)
    return None

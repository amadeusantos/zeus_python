from fastapi import APIRouter, status, Query, Depends
from typing import Optional, Any, Annotated
from uuid import UUID

from src.modules.user.models import User
from src.modules.user.exceptions import UserNotFoundException
from .validations import validate_email
from src.modules.user.schemas import UserCreateSchema, UserUpdateSchema, UserSchema
from .actions import sync_roles
from ..authentication import Authorization
from src.common.pagination import pagination
from ..password import hash_password
from src.modules.role.service import RoleService
from src.common.schemas import PaginationSchema, UserMinimalSchema, UserPrincipal, ordering_by

router = APIRouter(prefix="/users", tags=["users"])


async def get_user_by_id(id: UUID) -> User:
    user = await User.get_or_none(id=id).prefetch_related("roles")
    if not user:
        raise UserNotFoundException()
    return user


@router.post("", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def create_user(user_data: UserCreateSchema, _: UserPrincipal = Depends(Authorization(is_admin=True))):

    await validate_email(user_data.email)
    roles = await RoleService().get_roles_by_ids(user_data.role_ids)

    user_create = user_data.model_dump(exclude={"role_ids"})
    user_create["password"] = await hash_password(user_create["password"])

    user = await User.create(**user_create)
    await sync_roles(user, roles)
    return await get_user_by_id(user.id)


@router.get("", response_model=PaginationSchema[UserMinimalSchema])
async def get_users(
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
    filters: dict[str, Any] = {}

    if email:
        filters.setdefault("email", email)

    if active is not None:
        filters.setdefault("active", active)

    if full_name_contains:
        filters.setdefault("full_name__icontains", full_name_contains)

    orderings = []
    if ordering:
        orderings.append(ordering)
    return await pagination(User, page, size, orderings, filters)


@router.get("/{id}", response_model=UserSchema)
async def get_user(id: UUID, _: UserPrincipal = Depends(Authorization(is_admin=True))):
    return await get_user_by_id(id)


@router.patch("/{id}", response_model=UserSchema)
async def update_user(id: UUID, user_data: UserUpdateSchema, _: UserPrincipal = Depends(Authorization(is_admin=True))):
    user = await get_user_by_id(id)

    if user_data.email and user.email != user_data.email:
        await validate_email(user_data.email)

    if user_data.role_ids is not None:
        await sync_roles(user, await RoleService().get_roles_by_ids(user_data.role_ids))

    await user.update_from_dict(user_data.model_dump(exclude_unset=True, exclude={"role_ids"}))
    await user.save()
    return await get_user_by_id(user.id)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(id: UUID, _: UserPrincipal = Depends(Authorization(is_admin=True))):
    user = await get_user_by_id(id)
    await user.delete()
    return None

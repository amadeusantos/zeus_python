from fastapi import APIRouter, Depends

from .dependencies import AuthServiceDependency, get_current_user
from .schemas import AuthenticateSchema, TokenSchema, UserPrincipal

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/authenticate", response_model=TokenSchema)
async def authenticate(data: AuthenticateSchema, service: AuthServiceDependency):
    return await service.authenticate(data)


@router.get("/authenticated", response_model=UserPrincipal)
async def authenticated_user(user_principal: UserPrincipal = Depends(get_current_user)):
    return user_principal

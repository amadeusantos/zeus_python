from typing import List
from uuid import UUID

from pydantic import EmailStr

from src.common.schemas import BaseSchema, InputSchema, RoleMinimalSchema


class AuthenticateSchema(InputSchema):
    email: EmailStr
    password: str


class TokenSchema(BaseSchema):
    expires_in: int
    token_type: str
    access_token: str


class UserPrincipal(BaseSchema):
    id: UUID
    full_name: str
    email: str
    is_admin: bool
    roles: List[RoleMinimalSchema]

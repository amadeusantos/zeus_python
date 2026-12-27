from pydantic import BaseModel, EmailStr, Field

from src.common.schemas import InputSchema, RoleMinimalSchema, omittable


class RoleSchema(RoleMinimalSchema):
    description: str
    active: bool


class RoleCreateSchema(InputSchema):
    name: str = Field(min_length=2, max_length=128)
    description: str
    active: bool = True


class RoleUpdateSchema(BaseModel):
    name: str = omittable(min_length=2, max_length=128)
    description: str = omittable()
    active: bool = omittable()

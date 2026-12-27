from typing import List
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field


class InputSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BaseSchema(BaseModel):
    model_config = ConfigDict(use_enum_values=True, str_strip_whitespace=True, from_attributes=True)


class PaginationSchema[T](BaseSchema):
    page: int
    size: int
    total_items: int
    total_pages: int
    result: List[T]


def omittable(**constraints):
    """Campo de atualização parcial: pode ser omitido, mas não recebe null."""
    # O default não é validado; a factory evita publicar `"default": null` no OpenAPI.
    return Field(default_factory=lambda: None, **constraints)


def ordering_by(item_schema: type[BaseModel]) -> AfterValidator:
    """Restringe `ordering` aos campos do item da listagem, com ou sem `-`."""
    allowed = list(item_schema.model_fields)

    def validate(ordering: str) -> str:
        # Vazio equivale a não enviar.
        if ordering and ordering.removeprefix("-") not in allowed:
            raise ValueError(f"allowed fields are {', '.join(allowed)}")
        return ordering

    return AfterValidator(validate)


class UserMinimalSchema(BaseSchema):
    id: UUID
    full_name: str
    email: str
    active: bool
    is_admin: bool


class RoleMinimalSchema(BaseSchema):
    id: UUID
    name: str


class UserPrincipal(BaseSchema):
    id: UUID
    full_name: str
    email: str
    is_admin: bool
    roles: List[RoleMinimalSchema]

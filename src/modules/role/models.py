import uuid

from tortoise import fields
from tortoise.fields.db_defaults import Now
from tortoise.models import Model


class Role(Model):
    id = fields.UUIDField(primary_key=True, default=uuid.uuid4)
    name = fields.CharField(max_length=128, unique=True, index=True)
    description = fields.TextField(null=True)
    active = fields.BooleanField(default=True, index=True)
    created_at = fields.DatetimeField(auto_now_add=True, db_default=Now())
    updated_at = fields.DatetimeField(auto_now=True, db_default=Now())

    class Meta:
        table = "roles"

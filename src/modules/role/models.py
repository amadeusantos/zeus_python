import uuid

from tortoise import fields
from tortoise.models import Model


class Role(Model):
    id = fields.UUIDField(primary_key=True, default=uuid.uuid4)
    name = fields.CharField(max_length=128, unique=True, index=True)
    description = fields.TextField(null=True)
    active = fields.BooleanField(default=True, index=True)

    class Meta:
        table = "roles"

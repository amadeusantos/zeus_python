import uuid

from tortoise.models import Model
from tortoise import fields
from tortoise.fields.db_defaults import Now


class User(Model):
    id = fields.UUIDField(primary_key=True, default=uuid.uuid4)
    full_name = fields.CharField(max_length=256)
    email = fields.CharField(max_length=256, unique=True, index=True)
    password = fields.TextField()
    active = fields.BooleanField(default=True, index=True)
    is_admin = fields.BooleanField(default=False, index=True)
    created_at = fields.DatetimeField(auto_now_add=True, db_default=Now())
    updated_at = fields.DatetimeField(auto_now=True, db_default=Now())
    roles: fields.ManyToManyRelation = fields.ManyToManyField(
        "models.Role", related_name="users", through="user_roles", forward_key="role_id"
    )
    class Meta:
        table = "users"

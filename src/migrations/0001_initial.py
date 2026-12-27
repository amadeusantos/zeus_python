from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.fields.base import OnDelete
from uuid import uuid4
from tortoise import fields

class Migration(migrations.Migration):
    initial = True

    operations = [
        ops.CreateModel(
            name='Role',
            fields=[
                ('id', fields.UUIDField(primary_key=True, default=uuid4, unique=True, db_index=True)),
                ('name', fields.CharField(unique=True, db_index=True, max_length=128)),
                ('description', fields.TextField(null=True, unique=False)),
                ('active', fields.BooleanField(default=True, db_index=True)),
            ],
            options={'table': 'roles', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
        ops.CreateModel(
            name='User',
            fields=[
                ('id', fields.UUIDField(primary_key=True, default=uuid4, unique=True, db_index=True)),
                ('full_name', fields.CharField(max_length=256)),
                ('email', fields.CharField(unique=True, db_index=True, max_length=256)),
                ('password', fields.TextField(unique=False)),
                ('active', fields.BooleanField(default=True, db_index=True)),
                ('is_admin', fields.BooleanField(default=False, db_index=True)),
                ('roles', fields.ManyToManyField('models.Role', unique=True, db_constraint=True, through='user_roles', forward_key='role_id', backward_key='users_id', related_name='users', on_delete=OnDelete.CASCADE)),
            ],
            options={'table': 'users', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
    ]

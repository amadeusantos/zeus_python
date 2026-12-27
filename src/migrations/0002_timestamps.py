from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.fields.db_defaults import Now
from tortoise import fields

class Migration(migrations.Migration):
    dependencies = [('models', '0001_initial')]

    initial = False

    operations = [
        ops.AddField(
            model_name='Role',
            name='created_at',
            field=fields.DatetimeField(db_default=Now(), auto_now=False, auto_now_add=True),
        ),
        ops.AddField(
            model_name='Role',
            name='updated_at',
            field=fields.DatetimeField(db_default=Now(), auto_now=True, auto_now_add=False),
        ),
        ops.AddField(
            model_name='User',
            name='created_at',
            field=fields.DatetimeField(db_default=Now(), auto_now=False, auto_now_add=True),
        ),
        ops.AddField(
            model_name='User',
            name='updated_at',
            field=fields.DatetimeField(db_default=Now(), auto_now=True, auto_now_add=False),
        ),
    ]

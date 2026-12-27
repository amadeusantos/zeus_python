from tortoise.connection import get_connection
from tortoise.migrations.executor import MigrationExecutor

from src.config import envSettings
from src.database import TORTOISE_ORM
from src.infrastructure.persistence.tortoise_orm.models import User
from tests.guard import assert_test_database


async def recreate_schema() -> None:
    assert_test_database(envSettings.DATABASE_URL)
    await User._meta.db.execute_script("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    # O mesmo executor do `tortoise migrate`, sobre as conexões que o app já abriu.
    await MigrationExecutor(get_connection("default"), TORTOISE_ORM["apps"]).migrate()


async def clean_database() -> None:
    assert_test_database(envSettings.DATABASE_URL)
    await User._meta.db.execute_script("TRUNCATE TABLE user_roles, users, roles CASCADE;")

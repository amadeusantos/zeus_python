from tortoise import Tortoise

from src.config import envSettings
from src.infrastructure.persistence.tortoise_orm.models import User
from tests.guard import assert_test_database


async def recreate_schema() -> None:
    assert_test_database(envSettings.DATABASE_URL)
    await User._meta.db.execute_script("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    # Ainda não há migrations: o schema vem dos models.
    await Tortoise.generate_schemas(safe=False)


async def clean_database() -> None:
    assert_test_database(envSettings.DATABASE_URL)
    await User._meta.db.execute_script("TRUNCATE TABLE user_roles, users, roles CASCADE;")

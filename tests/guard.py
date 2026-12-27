"""Trava que impede a suíte (DROP SCHEMA, TRUNCATE) de tocar um banco que não seja de teste."""

from tortoise.backends.base.config_generator import expand_db_url

POSTGRES_ENGINES = {"tortoise.backends.asyncpg", "tortoise.backends.psycopg"}


def assert_test_database(database_url: str) -> None:
    # A URL é interpretada pelo próprio Tortoise, para avaliar o banco que seria de fato usado.
    config = expand_db_url(database_url)
    database = config["credentials"].get("database")

    if config["engine"] not in POSTGRES_ENGINES or not (database or "").endswith("_test"):
        raise RuntimeError(
            "Refusing to run tests against a non-test database "
            f"(engine={config['engine']}, database={database!r}). "
            "The database must be a Postgres one whose name ends with '_test'."
        )

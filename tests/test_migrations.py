"""Migrations do schema: a CLI, a migration inicial e a adoção em bancos existentes."""

import os
import subprocess  # nosec B404
import sys
from pathlib import Path
from urllib.parse import urlsplit

import asyncpg  # type: ignore[import-untyped]  # o pacote não publica tipos
import pytest
from tortoise import Tortoise
from tortoise.migrations.autodetector import MigrationAutodetector

from src.config import envSettings
from src.database import TORTOISE_ORM
from tests.guard import assert_test_database
from tests.official_schema import LEGACY_ROLES_ID_SCHEMA, OFFICIAL_SCHEMA

pytestmark = pytest.mark.anyio

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def tortoise_cli(database_url: str, *args: str) -> str:
    """Roda o comando documentado no README, como um operador faria."""
    command = Path(sys.executable).with_name("tortoise")
    # Falso positivo dos analisadores: comando do próprio projeto, sem shell e sem entrada externa.
    result = subprocess.run(  # nosec B603  # nosemgrep
        [command, "-c", "src.database.TORTOISE_ORM", *args],
        cwd=PROJECT_ROOT,
        env={**os.environ, "DATABASE_URL": database_url},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


async def execute_with_identifier(server: asyncpg.Connection, template: str, name: str) -> None:
    """Para comandos sem parâmetros, como `CREATE DATABASE`: o Postgres cita o identificador."""
    await server.execute(await server.fetchval(template, name))


@pytest.fixture
async def disposable_database():
    """Cria um banco vazio, só destes testes, e o remove no fim."""
    url = urlsplit(envSettings.DATABASE_URL)
    name = f"{url.path.removeprefix('/').removesuffix('_test')}_migrations_test"
    database_url = url._replace(path=f"/{name}").geturl()
    assert_test_database(database_url)

    server = await asyncpg.connect(envSettings.DATABASE_URL)
    try:
        await execute_with_identifier(
            server, "SELECT format('DROP DATABASE IF EXISTS %I WITH (FORCE)', $1::text)", name
        )
        await execute_with_identifier(server, "SELECT format('CREATE DATABASE %I', $1::text)", name)
        try:
            yield database_url
        finally:
            await execute_with_identifier(
                server, "SELECT format('DROP DATABASE %I WITH (FORCE)', $1::text)", name
            )
    finally:
        await server.close()


async def fetch(database_url: str, query: str) -> list[tuple]:
    connection = await asyncpg.connect(database_url)
    try:
        return [tuple(row) for row in await connection.fetch(query)]
    finally:
        await connection.close()


async def execute(database_url: str, script: str) -> None:
    connection = await asyncpg.connect(database_url)
    try:
        await connection.execute(script)
    finally:
        await connection.close()


async def describe_schema(database_url: str) -> dict[str, list[tuple]]:
    """Colunas, constraints e índices, sem a tabela de controle das migrations."""
    queries = {
        "columns": """
            SELECT c.relname, a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull,
                   pg_get_expr(d.adbin, d.adrelid)
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
            WHERE c.relnamespace = 'public'::regnamespace AND c.relkind = 'r'
              AND a.attnum > 0 AND NOT a.attisdropped AND c.relname <> 'tortoise_migrations'
            ORDER BY c.relname, a.attnum
        """,
        "constraints": """
            SELECT c.relname, k.conname, pg_get_constraintdef(k.oid)
            FROM pg_constraint k
            JOIN pg_class c ON c.oid = k.conrelid
            WHERE k.connamespace = 'public'::regnamespace AND c.relname <> 'tortoise_migrations'
            ORDER BY c.relname, k.conname
        """,
        "indexes": """
            SELECT tablename, indexname, indexdef FROM pg_indexes
            WHERE schemaname = 'public' AND tablename <> 'tortoise_migrations'
            ORDER BY tablename, indexname
        """,
    }
    return {name: await fetch(database_url, query) for name, query in queries.items()}


INSERT_DATA = """
INSERT INTO roles VALUES ('11111111-1111-1111-1111-111111111111', 'EDITOR', NULL, true);
INSERT INTO users VALUES
    ('22222222-2222-2222-2222-222222222222', 'Ana', 'ana@example.com', 'hash', true, false);
INSERT INTO user_roles VALUES
    ('22222222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111');
"""


async def read_data(database_url: str) -> list[list[tuple]]:
    return [
        await fetch(database_url, "SELECT * FROM users"),
        await fetch(database_url, "SELECT * FROM roles"),
        await fetch(database_url, "SELECT * FROM user_roles"),
    ]


async def test_models_have_no_changes_missing_from_the_migrations(application):
    # O mesmo cálculo do `makemigrations`, sem a escrita dos arquivos.
    pending = await MigrationAutodetector(Tortoise.apps, TORTOISE_ORM["apps"]).changes()

    assert [(writer.name, writer.operations) for writer in pending] == []


async def test_initial_migration_creates_the_official_schema(disposable_database):
    await execute(disposable_database, OFFICIAL_SCHEMA)
    official = await describe_schema(disposable_database)
    await execute(disposable_database, "DROP SCHEMA public CASCADE; CREATE SCHEMA public;")

    tortoise_cli(disposable_database, "migrate", "models", "0001_initial")

    assert await describe_schema(disposable_database) == official


async def test_initial_migration_can_be_unapplied_and_applied_again(disposable_database):
    tortoise_cli(disposable_database, "migrate")
    applied = await describe_schema(disposable_database)

    tortoise_cli(disposable_database, "downgrade", "models")

    assert await describe_schema(disposable_database) == {
        "columns": [],
        "constraints": [],
        "indexes": [],
    }
    assert "0001_initial" not in tortoise_cli(disposable_database, "history")

    tortoise_cli(disposable_database, "migrate")

    assert await describe_schema(disposable_database) == applied
    assert "0001_initial" in tortoise_cli(disposable_database, "history")


async def test_existing_database_adopts_the_initial_migration_keeping_its_data(
    disposable_database,
):
    await execute(disposable_database, OFFICIAL_SCHEMA)
    await execute(disposable_database, INSERT_DATA)
    schema, data = await describe_schema(disposable_database), await read_data(disposable_database)

    tortoise_cli(disposable_database, "migrate", "models", "0001_initial", "--fake")

    assert await describe_schema(disposable_database) == schema
    assert await read_data(disposable_database) == data
    assert "0001_initial" in tortoise_cli(disposable_database, "history")


async def test_database_with_roles_id_adopts_the_initial_migration_after_the_rename(
    disposable_database,
):
    await execute(disposable_database, LEGACY_ROLES_ID_SCHEMA)
    await execute(disposable_database, INSERT_DATA)
    data = await read_data(disposable_database)

    await execute(disposable_database, "ALTER TABLE user_roles RENAME COLUMN roles_id TO role_id;")
    tortoise_cli(disposable_database, "migrate", "models", "0001_initial", "--fake")

    assert await read_data(disposable_database) == data
    # O índice e a FK guardam os nomes antigos, e desfazer a migration não depende deles.
    tortoise_cli(disposable_database, "downgrade", "models")
    assert (await describe_schema(disposable_database))["columns"] == []

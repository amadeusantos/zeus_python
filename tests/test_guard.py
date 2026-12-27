"""A suíte apaga o schema e os dados, então só pode rodar num banco de teste."""

import os
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest

from tests.guard import assert_test_database


@pytest.mark.parametrize(
    "database_url",
    [
        "postgres://postgres:postgres@localhost:5434/auth_db_test",
        "asyncpg://postgres:postgres@localhost:5434/auth_db_test?maxsize=5",
    ],
)
def test_accepts_a_postgres_database_whose_name_ends_with_test(database_url):
    assert_test_database(database_url)


@pytest.mark.parametrize(
    "database_url",
    [
        "postgres://postgres:postgres@localhost:5432/auth_db",
        "postgres://postgres:postgres@localhost:5432/auth_test_db",
        "postgres://postgres:postgres@localhost:5432/",
        "postgres://postgres:postgres@db_test:5432/auth_db",
        "postgres://postgres:postgres@localhost:5432/auth_db?database=auth_db_test",
        "postgres://postgres:postgres@localhost:5432/auth_db?application_name=x_test",
        "sqlite://db_test",
    ],
)
def test_refuses_anything_else(database_url):
    with pytest.raises(RuntimeError, match="Refusing to run tests"):
        assert_test_database(database_url)


def test_refusal_message_does_not_leak_the_credentials():
    with pytest.raises(RuntimeError) as error:
        assert_test_database("postgres://someone:s3cr3t@localhost:5432/auth_db")

    assert "s3cr3t" not in str(error.value)


def test_suite_aborts_when_the_configured_database_is_not_a_test_one():
    # Porta 1: mesmo que a trava falhe, não há banco para conectar.
    env = {**os.environ, "TEST_DATABASE_URL": "postgres://postgres:postgres@127.0.0.1:1/auth_db"}

    # Falso positivo dos analisadores: argumentos fixos, sem shell e sem entrada externa.
    result = subprocess.run(  # nosec B603  # nosemgrep
        [sys.executable, "-m", "pytest", "tests/test_health.py", "-p", "no:cacheprovider"],
        cwd=Path(__file__).resolve().parent.parent,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode != 0
    assert "Refusing to run tests against a non-test database" in result.stdout + result.stderr

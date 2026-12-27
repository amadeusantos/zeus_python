"""Admin inicial: a regra, chamada contra o banco de teste, e o comando que a executa."""

import asyncio
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.config import EnvSettings, envSettings
from src.create_admin import AdminEmailInUseError, create_admin
from src.modules.user.models import User
from tests.helpers import DEFAULT_PASSWORD, WRONG_PASSWORD, bearer, create_user, login

pytestmark = pytest.mark.anyio

ADMIN_EMAIL = "admin@example.com"
ADMIN_VARIABLES = ("ADMIN_EMAIL", "ADMIN_PASSWORD")
PROJECT_ROOT = Path(__file__).resolve().parent.parent


async def stored_users() -> list[tuple]:
    return await User.all().order_by("email").values_list(
        "full_name", "email", "password", "active", "is_admin"
    )


async def test_creates_an_active_admin_who_can_log_in_and_use_admin_routes(client):
    assert await create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD) is True

    token = await login(client, ADMIN_EMAIL, DEFAULT_PASSWORD)
    response = await client.get("/users", headers=bearer(token))

    assert response.status_code == 200, response.text
    assert [(u["full_name"], u["email"], u["active"], u["is_admin"]) for u in response.json()["result"]] == [
        ("Admin", ADMIN_EMAIL, True, True)
    ]


async def test_running_again_neither_duplicates_the_admin_nor_changes_the_password(database):
    await create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD)
    created = await stored_users()

    assert await create_admin(ADMIN_EMAIL, WRONG_PASSWORD) is False

    assert await stored_users() == created


@pytest.mark.parametrize(
    "existing",
    [{"is_admin": False}, {"is_admin": True, "active": False}, {"is_admin": False, "active": False}],
    ids=["common", "inactive-admin", "inactive-common"],
)
async def test_refuses_an_email_of_a_user_who_is_not_an_active_admin(database, existing):
    await create_user(email=ADMIN_EMAIL, **existing)
    before = await stored_users()

    with pytest.raises(AdminEmailInUseError):
        await create_admin(ADMIN_EMAIL, WRONG_PASSWORD)

    assert await stored_users() == before


async def test_simultaneous_runs_leave_a_single_admin(database):
    results = await asyncio.gather(
        create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD), create_admin(ADMIN_EMAIL, DEFAULT_PASSWORD)
    )

    assert sorted(results) == [False, True]
    assert len(await stored_users()) == 1


# Comando


def write_env_file(directory: Path, variables: dict[str, str]) -> Path:
    env_file = directory / ".env"
    env_file.write_text("".join(f"{name}='{value}'\n" for name, value in variables.items()))
    return env_file


def run_command(directory: Path, variables: dict[str, str]) -> subprocess.CompletedProcess:
    """Roda `python -m src.create_admin` em `directory`, de onde o `.env` é lido."""
    environment = {name: value for name, value in os.environ.items() if name not in ADMIN_VARIABLES}
    environment |= {"PYTHONPATH": str(PROJECT_ROOT), **variables}
    # Falso positivo dos analisadores: módulo do próprio projeto, sem shell e sem entrada externa.
    result = subprocess.run(  # nosec B603  # nosemgrep
        [sys.executable, "-m", "src.create_admin"],
        cwd=directory,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert "Traceback" not in result.stderr, result.stderr
    return result


def admin_variables(email: str = ADMIN_EMAIL, password: str = DEFAULT_PASSWORD) -> dict[str, str]:
    return {"ADMIN_EMAIL": email, "ADMIN_PASSWORD": password}


def output_of(result: subprocess.CompletedProcess) -> str:
    return result.stdout + result.stderr


@pytest.mark.parametrize("source", ["environment", "env-file"])
async def test_command_creates_the_admin_once(client, tmp_path, source):
    variables = admin_variables()
    if source == "env-file":
        write_env_file(tmp_path, variables)
        variables = {}

    first = run_command(tmp_path, variables)
    second = run_command(tmp_path, variables)

    assert (first.returncode, second.returncode) == (0, 0), output_of(first) + output_of(second)
    assert "Admin criado" in first.stdout
    assert "Já existe" in second.stdout
    assert DEFAULT_PASSWORD not in output_of(first) + output_of(second)
    assert len(await stored_users()) == 1
    await login(client, ADMIN_EMAIL, DEFAULT_PASSWORD)


# Geradas sem caractere especial e curta demais, mas reconhecíveis se aparecerem na saída.
WEAK_PASSWORD = DEFAULT_PASSWORD.replace("!", "").replace("-", "").replace("_", "")
SHORT_PASSWORD = DEFAULT_PASSWORD[:7]


@pytest.mark.parametrize(
    "variables, expected",
    [
        (admin_variables(password=WEAK_PASSWORD), "ADMIN_PASSWORD: Value error, missing special character"),
        (admin_variables(password=SHORT_PASSWORD), "ADMIN_PASSWORD: String should have at least 8"),
        (admin_variables(email="not-an-email"), "ADMIN_EMAIL: value is not a valid email address"),
        ({"ADMIN_PASSWORD": DEFAULT_PASSWORD}, "Defina ADMIN_EMAIL"),
        ({"ADMIN_EMAIL": ADMIN_EMAIL}, "Defina ADMIN_PASSWORD"),
        # O texto vazio é o caso testado, não uma senha.
        ({"ADMIN_EMAIL": ADMIN_EMAIL, "ADMIN_PASSWORD": ""}, "Defina ADMIN_PASSWORD"),  # nosec B105
        ({}, "Defina ADMIN_EMAIL e ADMIN_PASSWORD"),
    ],
    ids=["weak", "short", "bad-email", "no-email", "no-password", "empty-password", "nothing"],
)
async def test_command_explains_refused_variables_without_showing_the_password(
    database, tmp_path, variables, expected
):
    result = run_command(tmp_path, variables)

    assert result.returncode == 1
    assert expected in result.stderr
    password = variables.get("ADMIN_PASSWORD")
    assert not password or password not in output_of(result)
    assert await stored_users() == []


async def test_command_fails_for_an_email_of_a_common_user(database, tmp_path):
    await create_user(email=ADMIN_EMAIL)
    before = await stored_users()

    result = run_command(tmp_path, admin_variables(password=WRONG_PASSWORD))

    assert result.returncode == 1
    assert "não é um admin ativo" in result.stderr
    assert WRONG_PASSWORD not in output_of(result)
    assert await stored_users() == before


async def test_command_asks_for_the_migrations_when_the_tables_are_missing(database, tmp_path):
    # Um `search_path` sem tabelas se comporta como um banco em que as migrations não rodaram.
    without_tables = f"{envSettings.DATABASE_URL}?schema=without_tables"

    result = run_command(tmp_path, {**admin_variables(), "DATABASE_URL": without_tables})

    assert result.returncode == 1
    assert "tortoise -c src.database.TORTOISE_ORM migrate" in result.stderr
    assert DEFAULT_PASSWORD not in output_of(result)
    assert await stored_users() == []


async def test_command_explains_an_unreachable_database(database, tmp_path):
    missing = envSettings.DATABASE_URL.removesuffix("_test") + "_missing_test"

    result = run_command(tmp_path, {**admin_variables(), "DATABASE_URL": missing})

    assert result.returncode == 1
    assert "Não foi possível conectar" in result.stderr


async def test_command_explains_invalid_configuration_without_showing_the_password(tmp_path):
    write_env_file(tmp_path, admin_variables())

    result = run_command(tmp_path, {"DATABASE_POOL_SIZE": "many"})

    assert result.returncode == 1
    assert "DATABASE_POOL_SIZE" in result.stderr
    assert DEFAULT_PASSWORD not in output_of(result)


# Configuração da API


async def test_api_settings_accept_the_admin_variables_in_the_env_file(tmp_path):
    env_file = write_env_file(tmp_path, admin_variables())

    settings = EnvSettings(_env_file=env_file)

    assert settings.DATABASE_URL == envSettings.DATABASE_URL
    assert DEFAULT_PASSWORD not in repr(settings)


async def test_api_settings_errors_do_not_show_the_env_file_values(tmp_path, monkeypatch):
    env_file = write_env_file(tmp_path, admin_variables())
    monkeypatch.delenv("SECRET_KEY")

    with pytest.raises(ValidationError) as raised:
        EnvSettings(_env_file=env_file)

    assert DEFAULT_PASSWORD[:4] not in str(raised.value)
    assert "SECRET_KEY" in str(raised.value)

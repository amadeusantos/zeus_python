"""Configuração do ORM, única para o app e para a CLI (`tortoise -c src.database.TORTOISE_ORM`)."""

from fastapi import FastAPI
from tortoise.backends.base.config_generator import expand_db_url
from tortoise.contrib.fastapi import RegisterTortoise

from src.config import envSettings


def _connection() -> dict:
    connection = expand_db_url(envSettings.DATABASE_URL)
    connection["credentials"]["maxsize"] = envSettings.DATABASE_POOL_SIZE
    return connection


TORTOISE_ORM = {
    "connections": {"default": _connection()},
    "apps": {
        "models": {
            "models": [
                "src.infrastructure.persistence.tortoise_orm.models",
                "src.modules.role.models",
            ],
            "default_connection": "default",
            "migrations": "src.migrations",
        }
    },
}


def register_orm(app: FastAPI) -> RegisterTortoise:
    """Abre o ORM ao entrar no contexto e fecha as conexões ao sair. Não gera schemas."""
    return RegisterTortoise(app, config=TORTOISE_ORM)

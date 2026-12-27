from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class EnvSettings(BaseSettings):
    # Sem `hide_input_in_errors`, um erro de configuração mostraria os valores do `.env`.
    model_config = SettingsConfigDict(env_file=".env", hide_input_in_errors=True)
    DATABASE_URL: str
    SECRET_KEY: str
    ARGON2_SALT_LENGTH: int = 16
    DATABASE_POOL_SIZE: int = 5
    # Só o `src.create_admin` usa. Precisam ser declaradas: chaves desconhecidas no `.env` são recusadas.
    ADMIN_EMAIL: str | None = None
    ADMIN_PASSWORD: SecretStr | None = None


envSettings = EnvSettings(**{})

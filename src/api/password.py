from anyio import CapacityLimiter, to_thread
from argon2 import PasswordHasher

from src.config import envSettings

# Cada hash usa 64 MiB: o limite próprio contém a memória sem disputar o limite padrão de threads do anyio.
# Criado no import, o anyio só instancia o limiter real no primeiro uso, já dentro do event loop.
hash_limiter = CapacityLimiter(4)


def _password_hasher() -> PasswordHasher:
    return PasswordHasher(salt_len=envSettings.ARGON2_SALT_LENGTH)


async def hash_password(password: str) -> str:
    return await to_thread.run_sync(_password_hasher().hash, password, limiter=hash_limiter)


async def verify_password(password_hash: str, password: str) -> None:
    """Propaga as exceções do argon2 quando a senha não confere ou o hash é inválido."""
    await to_thread.run_sync(_password_hasher().verify, password_hash, password, limiter=hash_limiter)

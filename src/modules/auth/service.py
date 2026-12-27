from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from argon2.exceptions import InvalidHashError, VerificationError

from src.config import envSettings
from src.modules.user.models import User

from .exceptions import InvalidCredentialsException, TokenInvalidException, UserInactiveException
from .password import verify_password
from .schemas import AuthenticateSchema, TokenSchema, UserPrincipal

JWT_ALGORITHM = "HS512"
JWT_LIFETIME = timedelta(days=1)


class AuthService:
    async def authenticate(self, data: AuthenticateSchema) -> TokenSchema:
        user = await User.get_or_none(email=data.email)
        if not user:
            raise InvalidCredentialsException()
        # A inatividade é verificada antes da senha.
        if not user.active:
            raise UserInactiveException()

        try:
            # `VerifyMismatchError` é subclasse de `VerificationError`.
            await verify_password(user.password, data.password)
        except (VerificationError, InvalidHashError) as exc:
            raise InvalidCredentialsException() from exc
        return self._issue_token(user.id)

    async def get_user_principal(self, access_token: str) -> UserPrincipal:
        """Carrega o usuário ativo dono do token, só com as roles ativas."""
        user_id = self._read_user_id(access_token)
        user = await User.get_or_none(id=user_id, active=True).prefetch_related("roles")
        if user is None:
            raise TokenInvalidException()
        return UserPrincipal(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            is_admin=user.is_admin,
            roles=[role for role in user.roles if role.active],
        )

    def _read_user_id(self, access_token: str) -> UUID:
        try:
            claims = jwt.decode(
                access_token,
                envSettings.SECRET_KEY,
                algorithms=[JWT_ALGORITHM],
                options={"require": ["sub", "exp"]},
            )
            return UUID(claims["sub"])
        except (jwt.PyJWTError, ValueError) as exc:
            raise TokenInvalidException() from exc

    def _issue_token(self, user_id: UUID) -> TokenSchema:
        claims = {
            "sub": str(user_id),
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + JWT_LIFETIME,
        }
        access_token = jwt.encode(claims, envSettings.SECRET_KEY, algorithm=JWT_ALGORITHM)
        expires_in = int(JWT_LIFETIME.total_seconds())
        # `bearer` é o tipo do token na resposta, não uma senha.
        return TokenSchema(access_token=access_token, token_type="bearer", expires_in=expires_in)  # nosec B106

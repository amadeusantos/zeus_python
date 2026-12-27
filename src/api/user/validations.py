from src.modules.user.exceptions import UserEmailAlreadyExistsException
from src.modules.user.models import User


async def validate_email(email: str):
    if await User.filter(email=email).exists():
        raise UserEmailAlreadyExistsException()

from src.common.exceptions import CoreException


class InvalidCredentialsException(CoreException):
    def __init__(self):
        super().__init__(status_code=401, message="Invalid email or password")

class UserInactiveException(CoreException):
    def __init__(self):
        super().__init__(status_code=403, message="User account is inactive")


class TokenInvalidException(CoreException):
    def __init__(self):
        super().__init__(status_code=401, message="Token is invalid or expired")


class ForbiddenException(CoreException):
    def __init__(self):
        super().__init__(status_code=403, message="User not authorized")

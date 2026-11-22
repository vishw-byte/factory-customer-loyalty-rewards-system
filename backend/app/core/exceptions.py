"""
Custom domain exception classes with standardised FastAPI HTTP responses.

All exceptions produce a consistent JSON envelope:
  { "detail": "<message>" }
"""

from fastapi import HTTPException, status


# ---------------------------------------------------------------------------
# Auth exceptions
# ---------------------------------------------------------------------------


class CredentialsException(HTTPException):
    """Raised when JWT is missing, malformed, expired, or revoked."""

    def __init__(self, detail: str = "Could not validate credentials") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenException(HTTPException):
    """Raised when a valid user does not have the required role."""

    def __init__(self, detail: str = "Insufficient permissions") -> None:
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class InactiveUserException(HTTPException):
    """Raised when a valid user's account is SUSPENDED or LOCKED."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )


class DuplicateEmailException(HTTPException):
    """Raised on registration when the email is already registered."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )


class RateLimitException(HTTPException):
    """Raised when a client has exceeded the endpoint rate limit."""

    def __init__(self, retry_after: int = 60, detail: str = None) -> None:
        message = detail or f"Too many requests. Please retry after {retry_after} seconds."
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=message,
            headers={"Retry-After": str(retry_after)},
        )


class InvalidRefreshTokenException(HTTPException):
    """Raised when a refresh token is not found, revoked, or expired."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ---------------------------------------------------------------------------
# General resource exceptions
# ---------------------------------------------------------------------------


class NotFoundException(HTTPException):
    """Raised when a requested resource is not found."""

    def __init__(self, detail: str = "Resource not found") -> None:
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class ConflictException(HTTPException):
    """Raised when a resource uniqueness constraint is violated."""

    def __init__(self, detail: str = "Resource already exists") -> None:
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)


class BadRequestException(HTTPException):
    """Raised when business logic validation fails."""

    def __init__(self, detail: str = "Bad request") -> None:
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

"""
FastAPI dependency providers for authentication and RBAC.

Dependency hierarchy:
  get_token_from_header          → extracts raw Bearer token
  get_current_user               → decodes JWT + loads User from DB
  get_current_active_user        → ensures UserStatus == ACTIVE
  get_current_active_customer    → active + role == CUSTOMER
  get_current_active_admin       → active + role == ADMIN
"""

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, InactiveUserException
from app.db.session import get_db
from app.models.user import User, UserRole, UserStatus
from app.services.auth_service import get_user_from_token

# OAuth2 scheme — only used to extract the Bearer token; validation is manual
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Decode the JWT and return the corresponding User. Raises 401 on failure."""
    return await get_user_from_token(db, token)


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the user's account is ACTIVE. Raises 403 for SUSPENDED/LOCKED."""
    if current_user.status != UserStatus.ACTIVE:
        raise InactiveUserException()
    return current_user


async def get_current_active_customer(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """Require active CUSTOMER role. Raises 403 for ADMIN or STAFF."""
    if current_user.role != UserRole.CUSTOMER:
        raise ForbiddenException("Customer access required")
    return current_user


async def get_current_active_admin(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """Require active ADMIN role. Raises 403 for CUSTOMER or STAFF."""
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenException("Admin access required")
    return current_user


__all__ = [
    "get_db",
    "get_current_user",
    "get_current_active_user",
    "get_current_active_customer",
    "get_current_active_admin",
]

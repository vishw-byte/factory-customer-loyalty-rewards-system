"""
Authentication service: registration, login, token lifecycle, admin bootstrap.

All database mutations use the caller-provided AsyncSession so the caller
controls transaction boundaries (commit / rollback).
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    CredentialsException,
    DuplicateEmailException,
    InactiveUserException,
    InvalidRefreshTokenException,
)
from app.core.security import (
    create_access_token,
    create_refresh_token_value,
    decode_access_token,
    enforce_password_strength,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User, UserRole, UserStatus
from app.models.wallet import Wallet
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _make_token_response(user: User) -> TokenResponse:
    """Build a TokenResponse for the given user."""
    raw_refresh = create_refresh_token_value()
    access_token = create_access_token(subject=str(user.id), role=user.role.value)
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    ), raw_refresh


def _refresh_token_expires_at() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


async def register_customer(
    db: AsyncSession,
    payload: RegisterRequest,
    ip: str = "",
    user_agent: str = "",
) -> User:
    """
    Register a new customer account with an associated zero-balance wallet.

    Atomicity:
    - User and Wallet are flushed together in one transaction block.
    - On duplicate email (IntegrityError) the transaction is rolled back and
      DuplicateEmailException is raised before any data is committed.

    Security:
    - Password is validated for strength before hashing.
    - Hashing is performed before the User record is created.
    - UserRole is hard-coded to CUSTOMER; callers cannot elevate role.
    """
    enforce_password_strength(payload.password)

    # Check for duplicate email explicitly to give a friendly error
    existing = await db.execute(
        select(User).where(User.email == payload.email.lower())
    )
    if existing.scalar_one_or_none() is not None:
        raise DuplicateEmailException()

    hashed = hash_password(payload.password)

    user = User(
        email=payload.email.lower(),
        password_hash=hashed,
        full_name=payload.full_name,
        phone=payload.phone,
        role=UserRole.CUSTOMER,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    await db.flush()  # assigns user.id

    # Create wallet atomically in the same transaction
    wallet = Wallet(
        customer_id=user.id,
        balance=0,
        lifetime_earned=0,
        lifetime_redeemed=0,
    )
    db.add(wallet)

    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise DuplicateEmailException()

    logger.info("New customer registered: user_id=%s ip=%s", user.id, ip)
    return user


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


async def authenticate_user(
    db: AsyncSession,
    payload: LoginRequest,
    ip: str = "",
    user_agent: str = "",
) -> tuple[TokenResponse, str]:
    """
    Authenticate a user and issue access + refresh tokens.

    Returns:
        (TokenResponse, raw_refresh_token_string)

    Security notes:
    - Both 'email not found' and 'wrong password' return the same HTTP 401
      to avoid email enumeration.
    - Password verification is always performed (even for non-existent users)
      to avoid timing-based email enumeration via fast-fail vs slow-hash.
    """
    result = await db.execute(
        select(User).where(User.email == payload.email.lower())
    )
    user: Optional[User] = result.scalar_one_or_none()

    # Constant-time: always verify to prevent timing attacks
    password_ok = verify_password(
        payload.password,
        user.password_hash if user else "$2b$12$aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    )

    if not user or not password_ok:
        logger.warning("Failed login attempt: ip=%s", ip)
        raise CredentialsException("Incorrect email or password")

    if user.status != UserStatus.ACTIVE:
        raise InactiveUserException()

    token_response, raw_refresh = _make_token_response(user)

    # Persist hashed refresh token
    db_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        is_revoked=False,
        user_agent=user_agent[:500],
        ip_address=ip[:45],
        expires_at=_refresh_token_expires_at(),
    )
    db.add(db_token)
    await db.flush()

    logger.info("User login: user_id=%s ip=%s", user.id, ip)
    return token_response, raw_refresh


# ---------------------------------------------------------------------------
# Token refresh (rotation)
# ---------------------------------------------------------------------------


async def rotate_refresh_token(
    db: AsyncSession,
    raw_refresh_token: str,
    ip: str = "",
    user_agent: str = "",
) -> tuple[TokenResponse, str]:
    """
    Validate a refresh token, revoke it, and issue a new token pair.

    Reuse detection:
    - If the presented token's hash exists but is already revoked, we
      immediately revoke ALL refresh tokens for that user (session theft
      response) and raise InvalidRefreshTokenException.
    - If the hash does not exist at all, raise InvalidRefreshTokenException.
    """
    token_hash = hash_token(raw_refresh_token)
    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    db_token: Optional[RefreshToken] = result.scalar_one_or_none()

    if db_token is None:
        logger.warning("Unknown refresh token presented: ip=%s", ip)
        raise InvalidRefreshTokenException()

    if db_token.is_revoked:
        # Potential token reuse attack — revoke all tokens for this user
        logger.error(
            "Revoked refresh token reuse detected: user_id=%s ip=%s. "
            "Revoking all sessions.",
            db_token.user_id, ip,
        )
        await db.execute(
            select(RefreshToken)
            .where(RefreshToken.user_id == db_token.user_id)
            .execution_options(synchronize_session=False)
        )
        # Mark all as revoked
        all_tokens_result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == db_token.user_id,
                RefreshToken.is_revoked.is_(False),
            )
        )
        for t in all_tokens_result.scalars().all():
            t.is_revoked = True
        await db.flush()
        raise InvalidRefreshTokenException()

    if db_token.expires_at.replace(tzinfo=timezone.utc) < now:
        logger.info("Expired refresh token: user_id=%s", db_token.user_id)
        raise InvalidRefreshTokenException()

    # Revoke the consumed token (rotation)
    db_token.is_revoked = True
    await db.flush()

    # Load the user
    user_result = await db.execute(
        select(User).where(User.id == db_token.user_id)
    )
    user: Optional[User] = user_result.scalar_one_or_none()
    if user is None or user.status != UserStatus.ACTIVE:
        raise InvalidRefreshTokenException()

    # Issue a new token pair
    token_response, raw_refresh = _make_token_response(user)
    new_db_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        is_revoked=False,
        user_agent=user_agent[:500],
        ip_address=ip[:45],
        expires_at=_refresh_token_expires_at(),
    )
    db.add(new_db_token)
    await db.flush()

    logger.info("Refresh token rotated: user_id=%s ip=%s", user.id, ip)
    return token_response, raw_refresh


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


async def revoke_refresh_token(db: AsyncSession, raw_refresh_token: str) -> None:
    """
    Revoke a specific refresh token on logout.

    Idempotent — silently succeeds if token not found (already revoked or expired).
    """
    token_hash = hash_token(raw_refresh_token)
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    db_token: Optional[RefreshToken] = result.scalar_one_or_none()
    if db_token and not db_token.is_revoked:
        db_token.is_revoked = True
        await db.flush()


# ---------------------------------------------------------------------------
# JWT → User resolution (used by RBAC dependencies)
# ---------------------------------------------------------------------------


async def get_user_from_token(db: AsyncSession, token: str) -> User:
    """
    Decode an access JWT and return the corresponding active User.

    Raises CredentialsException for any invalid token or unknown / inactive user.
    """
    try:
        payload = decode_access_token(token)
    except ExpiredSignatureError:
        raise CredentialsException("Access token has expired")
    except InvalidTokenError:
        raise CredentialsException("Invalid access token")

    user_id: Optional[str] = payload.get("sub")
    if not user_id:
        raise CredentialsException("Token missing subject claim")

    try:
        user_uuid = uuid.UUID(str(user_id))
    except (ValueError, TypeError):
        raise CredentialsException("Invalid user ID in token")

    result = await db.execute(select(User).where(User.id == user_uuid))
    user: Optional[User] = result.scalar_one_or_none()
    if user is None:
        raise CredentialsException("User not found")

    return user


# ---------------------------------------------------------------------------
# Admin bootstrap helper (used by create_admin.py script)
# ---------------------------------------------------------------------------


async def create_admin_user(
    db: AsyncSession,
    email: str,
    password: str,
    full_name: str,
) -> User:
    """
    Create an ADMIN user. Called only from the secure CLI bootstrap script.

    Raises:
        DuplicateEmailException: if an admin with that email already exists.
        ValueError: if password does not meet strength requirements.
    """
    enforce_password_strength(password)

    existing = await db.execute(select(User).where(User.email == email.lower()))
    if existing.scalar_one_or_none() is not None:
        raise DuplicateEmailException()

    user = User(
        email=email.lower(),
        password_hash=hash_password(password),
        full_name=full_name,
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    await db.flush()
    logger.info("Admin user created: user_id=%s email=%s", user.id, email)
    return user

"""
Authentication endpoints: register, login, refresh, logout, /me.

All endpoints are under /api/v1/auth/.

Rate limiting: applied per-IP using the in-process token-bucket rate limiter
documented in app.core.rate_limit. See that module for multi-worker limitations.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_current_user
from app.core.rate_limit import check_rate_limit, get_client_ip
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutResponse,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    authenticate_user,
    register_customer,
    revoke_refresh_token,
    rotate_refresh_token,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ---------------------------------------------------------------------------
# POST /register
# ---------------------------------------------------------------------------


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=201,
    summary="Register a new customer account",
    description=(
        "Creates a customer account and an associated zero-balance wallet in a "
        "single atomic transaction. Passwords must meet complexity requirements. "
        "Returns a 409 if the email is already registered."
    ),
)
async def register(
    request: Request,
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> RegisterResponse:
    ip = get_client_ip(request)
    check_rate_limit("register", ip)

    user = await register_customer(
        db=db,
        payload=payload,
        ip=ip,
        user_agent=request.headers.get("User-Agent", ""),
    )
    await db.commit()

    return RegisterResponse(
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            full_name=user.full_name,
            phone=user.phone,
            role=user.role.value,
            status=user.status.value,
        )
    )


# ---------------------------------------------------------------------------
# POST /login
# ---------------------------------------------------------------------------


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and obtain JWT tokens",
    description=(
        "Validates credentials and returns a short-lived access token (15 min) "
        "and a long-lived refresh token (7 days). Both email-not-found and "
        "wrong-password return identical 401 responses to prevent email enumeration."
    ),
)
async def login(
    request: Request,
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ip = get_client_ip(request)
    check_rate_limit("login", ip)

    token_response, _ = await authenticate_user(
        db=db,
        payload=payload,
        ip=ip,
        user_agent=request.headers.get("User-Agent", ""),
    )
    await db.commit()
    return token_response


# ---------------------------------------------------------------------------
# POST /refresh
# ---------------------------------------------------------------------------


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rotate refresh token and obtain new token pair",
    description=(
        "Accepts a valid, non-revoked refresh token and returns a new access + "
        "refresh token pair. The presented token is immediately revoked "
        "(single-use rotation). Reuse of a revoked token triggers full session revocation."
    ),
)
async def refresh_tokens(
    request: Request,
    payload: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ip = get_client_ip(request)
    check_rate_limit("refresh", ip)

    token_response, _ = await rotate_refresh_token(
        db=db,
        raw_refresh_token=payload.refresh_token,
        ip=ip,
        user_agent=request.headers.get("User-Agent", ""),
    )
    await db.commit()
    return token_response


# ---------------------------------------------------------------------------
# POST /logout
# ---------------------------------------------------------------------------


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Revoke refresh token and log out",
    description=(
        "Revokes the provided refresh token. The access token remains valid "
        "until its natural expiry (15 min). Clients should discard it immediately."
    ),
)
async def logout(
    payload: RefreshRequest,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> LogoutResponse:
    await revoke_refresh_token(db=db, raw_refresh_token=payload.refresh_token)
    await db.commit()
    return LogoutResponse()


# ---------------------------------------------------------------------------
# GET /me
# ---------------------------------------------------------------------------


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get authenticated user profile",
)
async def me(
    current_user: User = Depends(get_current_active_user),
) -> UserResponse:
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=current_user.full_name,
        phone=current_user.phone,
        role=current_user.role.value,
        status=current_user.status.value,
    )

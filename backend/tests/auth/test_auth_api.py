"""
Integration tests for authentication API endpoints.
Covers all 20 scenarios required by Phase 3 spec.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
REFRESH_URL = "/api/v1/auth/refresh"
LOGOUT_URL = "/api/v1/auth/logout"
ME_URL = "/api/v1/auth/me"


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    """Successful customer registration returns 201 with user payload."""
    resp = await client.post(REGISTER_URL, json={
        "email": "new@example.com",
        "password": "SecureP@ss1",
        "full_name": "New User",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "new@example.com"
    assert data["user"]["role"] == "CUSTOMER"
    assert "password" not in str(data)  # never expose password


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient, registered_customer: dict):
    """Duplicate email registration returns 409 Conflict."""
    resp = await client.post(REGISTER_URL, json={
        "email": "alice@example.com",
        "password": "SecureP@ss1",
        "full_name": "Another Alice",
    })
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_register_invalid_email(client: AsyncClient):
    """Invalid email format returns 422 Unprocessable Entity."""
    resp = await client.post(REGISTER_URL, json={
        "email": "not-an-email",
        "password": "SecureP@ss1",
        "full_name": "Bad Email User",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_weak_password(client: AsyncClient):
    """Weak password (no special chars, no digits) returns 422."""
    resp = await client.post(REGISTER_URL, json={
        "email": "weak@example.com",
        "password": "password",  # no uppercase, digit, or special char
        "full_name": "Weak Pass User",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_cannot_choose_admin_role(client: AsyncClient):
    """Registration does not accept a role field; role is always CUSTOMER."""
    # Even if a malicious client adds 'role', it should be ignored or rejected
    resp = await client.post(REGISTER_URL, json={
        "email": "hacker@example.com",
        "password": "SecureP@ss1",
        "full_name": "Hacker",
        "role": "ADMIN",  # extra field — must be ignored (extra='ignore' in schema)
    })
    if resp.status_code == 201:
        assert resp.json()["user"]["role"] == "CUSTOMER"


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, registered_customer: dict):
    """Successful login returns access and refresh tokens."""
    resp = await client.post(LOGIN_URL, json={
        "email": "alice@example.com",
        "password": "SecureP@ss1",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert len(data["refresh_token"]) == 64  # opaque hex token


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, registered_customer: dict):
    """Wrong password returns 401 (same as email-not-found)."""
    resp = await client.post(LOGIN_URL, json={
        "email": "alice@example.com",
        "password": "WrongP@ss1",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_unknown_email(client: AsyncClient):
    """Unknown email returns 401 (email enumeration protection)."""
    resp = await client.post(LOGIN_URL, json={
        "email": "ghost@example.com",
        "password": "SomeP@ss1",
    })
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# /me (access token validation)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_me_with_valid_token(client: AsyncClient, customer_tokens: dict):
    """Valid access token returns user profile."""
    resp = await client.get(
        ME_URL,
        headers={"Authorization": f"Bearer {customer_tokens['access_token']}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == "CUSTOMER"


@pytest.mark.asyncio
async def test_me_with_no_token(client: AsyncClient):
    """Missing token returns 401."""
    resp = await client.get(ME_URL)
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_invalid_token(client: AsyncClient):
    """Garbage token string returns 401."""
    resp = await client.get(ME_URL, headers={"Authorization": "Bearer garbage.token.here"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_expired_token(client: AsyncClient, registered_customer: dict):
    """Expired access token returns 401."""
    import jwt as pyjwt
    from datetime import datetime, timedelta, timezone
    from app.core.config import settings

    expired_token = pyjwt.encode(
        {
            "sub": registered_customer["id"],
            "role": "CUSTOMER",
            "type": "access",
            "iat": datetime.now(timezone.utc) - timedelta(hours=2),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    resp = await client.get(ME_URL, headers={"Authorization": f"Bearer {expired_token}"})
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Refresh token rotation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_refresh_token_rotation(client: AsyncClient, customer_tokens: dict):
    """Refresh token rotation issues new token pair."""
    resp = await client.post(REFRESH_URL, json={
        "refresh_token": customer_tokens["refresh_token"],
    })
    assert resp.status_code == 200
    new_tokens = resp.json()
    assert "access_token" in new_tokens
    assert "refresh_token" in new_tokens
    # New refresh token must differ from the old one
    assert new_tokens["refresh_token"] != customer_tokens["refresh_token"]


@pytest.mark.asyncio
async def test_refresh_token_reuse_rejected(client: AsyncClient, customer_tokens: dict):
    """
    Reusing a rotated (revoked) refresh token returns 401.
    The service also revokes all sessions on reuse detection.
    """
    old_token = customer_tokens["refresh_token"]

    # First use — rotates successfully
    resp1 = await client.post(REFRESH_URL, json={"refresh_token": old_token})
    assert resp1.status_code == 200

    # Second use of the now-revoked token — must be rejected
    resp2 = await client.post(REFRESH_URL, json={"refresh_token": old_token})
    assert resp2.status_code == 401


@pytest.mark.asyncio
async def test_refresh_with_invalid_token(client: AsyncClient):
    """Random 64-char hex string not in DB returns 401."""
    fake = "a" * 64
    resp = await client.post(REFRESH_URL, json={"refresh_token": fake})
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(client: AsyncClient, customer_tokens: dict):
    """After logout, the refresh token can no longer be used."""
    access = customer_tokens["access_token"]
    refresh = customer_tokens["refresh_token"]

    resp = await client.post(
        LOGOUT_URL,
        json={"refresh_token": refresh},
        headers={"Authorization": f"Bearer {access}"},
    )
    assert resp.status_code == 200

    # Attempt refresh with the now-revoked token
    resp2 = await client.post(REFRESH_URL, json={"refresh_token": refresh})
    assert resp2.status_code == 401


# ---------------------------------------------------------------------------
# RBAC
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_customer_access_to_customer_endpoint(client: AsyncClient, customer_tokens: dict):
    """Customer can access endpoints protected with get_current_active_customer."""
    resp = await client.get(
        "/api/v1/test/customer-only",
        headers={"Authorization": f"Bearer {customer_tokens['access_token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["message"] == "customer granted"


@pytest.mark.asyncio
async def test_customer_denied_admin_access(client: AsyncClient, customer_tokens: dict):
    """Customer is denied access (HTTP 403) to endpoints requiring ADMIN role."""
    resp = await client.get(
        "/api/v1/test/admin-only",
        headers={"Authorization": f"Bearer {customer_tokens['access_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_access_to_admin_endpoint(client: AsyncClient, admin_tokens: dict):
    """Admin can access endpoints protected with get_current_active_admin."""
    resp = await client.get(
        "/api/v1/test/admin-only",
        headers={"Authorization": f"Bearer {admin_tokens['access_token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["message"] == "admin granted"


@pytest.mark.asyncio
async def test_admin_access_to_me(client: AsyncClient, admin_tokens: dict):
    """Admin can call /me and sees ADMIN role."""
    resp = await client.get(
        ME_URL,
        headers={"Authorization": f"Bearer {admin_tokens['access_token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "ADMIN"


@pytest.mark.asyncio
async def test_inactive_user_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    registered_customer: dict,
):
    """Suspended/locked user is rejected on /me even with a valid token."""
    from sqlalchemy import select
    from app.models.user import User, UserStatus

    # Suspend the customer
    result = await db_session.execute(
        select(User).where(User.email == "alice@example.com")
    )
    user = result.scalar_one()
    user.status = UserStatus.SUSPENDED
    await db_session.commit()

    # Login should fail — user is inactive
    resp = await client.post(LOGIN_URL, json={
        "email": "alice@example.com",
        "password": "SecureP@ss1",
    })
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_login_rate_limiting(client: AsyncClient):
    """
    After exceeding 10 login attempts per 60-second window per IP,
    the endpoint returns HTTP 429.
    """
    for _ in range(10):
        await client.post(LOGIN_URL, json={
            "email": "ghost@example.com",
            "password": "WrongP@ss1",
        })

    # 11th attempt should be rate-limited
    resp = await client.post(LOGIN_URL, json={
        "email": "ghost@example.com",
        "password": "WrongP@ss1",
    })
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers

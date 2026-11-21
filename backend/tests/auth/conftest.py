"""Pytest fixtures for Phase 3 authentication tests."""

from typing import AsyncGenerator
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
import app.core.rate_limit as _rl_module


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Clear in-process rate-limit state between tests to prevent bleed-through."""
    _rl_module._buckets.clear()
    yield
    _rl_module._buckets.clear()

# In-memory SQLite for auth tests
AUTH_TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

auth_test_engine = create_async_engine(
    AUTH_TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

AuthTestSession = async_sessionmaker(
    bind=auth_test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Per-test isolated session with schema setup and teardown."""
    async with auth_test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AuthTestSession() as session:
        try:
            yield session
        finally:
            await session.close()
    async with auth_test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """HTTPX async client with DB dependency override."""
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


# Convenience fixtures for registered users

CUSTOMER_EMAIL = "alice@example.com"
CUSTOMER_PASSWORD = "SecureP@ss1"
CUSTOMER_NAME = "Alice Customer"

ADMIN_EMAIL = "admin@factory.com"
ADMIN_PASSWORD = "AdminP@ss1!"
ADMIN_NAME = "Factory Admin"


# Register test routes for RBAC verification
from fastapi import Depends
from app.api.deps import get_current_active_admin, get_current_active_customer
from app.models.user import User

@app.get("/api/v1/test/customer-only")
async def _test_customer_only(user: User = Depends(get_current_active_customer)):
    return {"message": "customer granted", "user_id": str(user.id)}

@app.get("/api/v1/test/admin-only")
async def _test_admin_only(user: User = Depends(get_current_active_admin)):
    return {"message": "admin granted", "user_id": str(user.id)}


@pytest.fixture
async def registered_customer(client: AsyncClient) -> dict:
    """Register and return a fresh customer."""
    resp = await client.post("/api/v1/auth/register", json={
        "email": CUSTOMER_EMAIL,
        "password": CUSTOMER_PASSWORD,
        "full_name": CUSTOMER_NAME,
    })
    assert resp.status_code == 201
    return resp.json()["user"]


@pytest.fixture
async def customer_tokens(client: AsyncClient, registered_customer: dict) -> dict:
    """Login and return token pair for the registered customer."""
    resp = await client.post("/api/v1/auth/login", json={
        "email": CUSTOMER_EMAIL,
        "password": CUSTOMER_PASSWORD,
    })
    assert resp.status_code == 200
    return resp.json()


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> dict:
    """Create an admin user directly in the DB and return login tokens."""
    from app.services.auth_service import create_admin_user, authenticate_user
    from app.schemas.auth import LoginRequest

    admin = await create_admin_user(
        db=db_session,
        email=ADMIN_EMAIL,
        password=ADMIN_PASSWORD,
        full_name=ADMIN_NAME,
    )
    await db_session.commit()
    return {"id": str(admin.id), "email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}


@pytest.fixture
async def admin_tokens(client: AsyncClient, admin_user: dict) -> dict:
    """Login and return token pair for admin."""
    resp = await client.post("/api/v1/auth/login", json={
        "email": admin_user["email"],
        "password": admin_user["password"],
    })
    assert resp.status_code == 200
    return resp.json()
